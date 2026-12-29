"""Butchies Video Converter AI – wandelt Videos mit KI-Hilfe in H.264 / H.265 um.

Eigenständiges Programm (liegt nur im selben Repo wie das ffmpeg_encode Studio).
Technik: Python-Standardbibliothek + FFmpeg/FFprobe (vom Installer mitgeliefert). Oberfläche in einem
rahmenlosen Programmfenster (WebView2 über pywebview); ohne WebView2 öffnet sich ein Edge/Chrome-App-Fenster.
"""
import concurrent.futures, hashlib, json, mimetypes, os, re, secrets, shutil, signal, subprocess, sys, tempfile, threading, time
import urllib.parse, urllib.request, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP_NAME = 'Butchies Video Converter'
VERSION = '3.0.105'   # interne Bau-Nummer (nur für den Updater)
SHOW = '1.0'        # angezeigte Version (Nutzerwunsch: bleibt 1.0)
FROZEN = getattr(sys, 'frozen', False)
BASE = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
UI = BASE / 'ui'
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
HOME = Path(os.environ.get('APPDATA') or Path.home() / '.config') / APP_NAME
STAGE = Path(tempfile.mkdtemp(prefix='butchies-converter-'))
CONFIG_FILE = HOME / 'config.json'
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
TOKEN = secrets.token_urlsafe(16)
LAST_PING = [time.time()]
NATIVE = [False]
WIN = [None]           # pywebview-Fenster (für Datei-Dialoge)
VIDEXT = {'.mp4', '.m4v', '.mkv', '.mov', '.avi', '.ts', '.m2ts', '.mts', '.wmv', '.webm', '.flv', '.mpg', '.mpeg', '.vob',
          '.3gp', '.divx', '.ogv', '.mxf', '.rmvb', '.asf'}
SKIP_DIRS = {'$recycle.bin', 'system volume information', '_papierkorb', '.trash', '.trashes'}
FILES = {}             # id -> Datei-Info (Pfad, ffprobe-Daten)
JOBS = {}              # id -> Umwandlung
QUEUE = []
QLOCK = threading.Lock()
QEVENT = threading.Event()
TASKS = {}             # id -> Hintergrund-Aufgabe (VMAF, Vorher/Nachher, Bild-Abgleich)
HW = {}                # Encoder -> funktioniert?
FILTERS = {'libvmaf': False, 'zscale': False}
GPU = []
HW_DONE = threading.Event()
STREAMS = {}           # Player: Client -> laufender ffmpeg
TMDB_CACHE = {}
POWER = {'timer': None}
LANG3 = {'ger': 'de', 'deu': 'de', 'de': 'de', 'eng': 'en', 'en': 'en', 'ita': 'it', 'it': 'it', 'fre': 'fr', 'fra': 'fr', 'fr': 'fr',
         'spa': 'es', 'es': 'es', 'tur': 'tr', 'pol': 'pl', 'rus': 'ru', 'jpn': 'ja', 'dut': 'nl', 'nld': 'nl', 'por': 'pt'}
TEXT_SUBS = {'subrip', 'srt', 'ass', 'ssa', 'mov_text', 'webvtt', 'text'}
HW_ENCODERS = ('h264_amf', 'hevc_amf', 'h264_nvenc', 'hevc_nvenc', 'h264_qsv', 'hevc_qsv')
TONEMAP = 'zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:rin=tv:t=linear:npl=100:p=bt2020,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p'


# ---------- Hilfsfunktionen ----------
def find_tool(name):
    exe = name + ('.exe' if os.name == 'nt' else '')
    for d in (APP_DIR / 'ffmpeg' / 'bin', APP_DIR / 'ffmpeg', APP_DIR, BASE / 'ffmpeg' / 'bin'):
        if (d / exe).is_file():
            return str(d / exe)
    env = os.environ.get('FFMPEG_DIR')
    if env and (Path(env) / exe).is_file():
        return str(Path(env) / exe)
    return shutil.which(name)


FFMPEG = find_tool('ffmpeg')
FFPROBE = find_tool('ffprobe')


def run(args, timeout=60, cwd=None):
    return subprocess.run(args, capture_output=True, timeout=timeout, creationflags=NO_WINDOW, stdin=subprocess.DEVNULL, cwd=cwd)


def popen(args, cwd=None):
    return subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, cwd=cwd,
                            creationflags=NO_WINDOW)


CONF_LOCK = threading.RLock()


def load_config():
    for _ in range(5):
        try:
            with CONF_LOCK:
                return json.loads(CONFIG_FILE.read_text(encoding='utf-8'))
        except FileNotFoundError:
            return {}
        except (OSError, ValueError):
            time.sleep(0.05)
    return {}


def save_config(conf):
    """Sicher speichern: erst in eine Hilfsdatei, dann austauschen – so kann die Einstellungsdatei nie halb leer sein."""
    with CONF_LOCK:
        HOME.mkdir(parents=True, exist_ok=True)
        tmp = CONFIG_FILE.with_suffix('.tmp')
        tmp.write_text(json.dumps(conf, indent=1, ensure_ascii=False), encoding='utf-8')
        for i in range(10):
            try:
                os.replace(tmp, CONFIG_FILE)
                return
            except PermissionError:
                time.sleep(0.05 * (i + 1))
        CONFIG_FILE.write_text(json.dumps(conf, indent=1, ensure_ascii=False), encoding='utf-8')


def update_config(**kw):
    with CONF_LOCK:
        conf = load_config()
        add = kw.pop('lsset', None)
        dele = kw.pop('lsdel', None)
        conf.update(kw)
        if isinstance(add, dict):          # nur geänderte Werte (zwei Fenster überschreiben sich sonst gegenseitig)
            conf['ls'] = dict(conf.get('ls') or {}, **add)
        if isinstance(dele, list):         # Schlüssel entfernen (Auf Standard)
            conf['ls'] = {k: v for k, v in (conf.get('ls') or {}).items() if k not in dele}
        save_config(conf)
        return conf


def videos_folder():
    base = Path.home() / 'Videos'
    if os.name == 'nt':
        try:
            import ctypes, uuid
            g = uuid.UUID('18989B1D-99B5-455B-841C-AB7C74E4DDFC').bytes_le
            guid = (ctypes.c_byte * 16)(*g)
            p = ctypes.c_wchar_p()
            if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(p)) == 0:
                base = Path(p.value)
                ctypes.windll.ole32.CoTaskMemFree(p)
        except Exception:  # noqa: BLE001
            pass
    return base


def default_outdir():
    """Vom Installer vorgeschlagener Ordner (Laufwerk mit dem meisten freien Speicher), sonst Videos\\Butchies Converter."""
    try:
        data = json.loads((APP_DIR / 'install.json').read_text(encoding='utf-8-sig'))
        if data.get('outdir'):
            return data['outdir']
    except (OSError, ValueError):
        pass
    return str(videos_folder() / 'Butchies Converter')


def outdir():
    return load_config().get('outdir') or default_outdir()


def disks():
    """Feste Laufwerke mit freiem Speicher (Windows) – größter freier Platz zuerst."""
    out = []
    if os.name == 'nt':
        import ctypes
        k = ctypes.windll.kernel32
        for letter in 'CDEFGHIJKLMNOPQRSTUVWXYZ':
            root = letter + ':\\'
            if k.GetDriveTypeW(root) != 3:
                continue
            free, total = ctypes.c_ulonglong(), ctypes.c_ulonglong()
            if k.GetDiskFreeSpaceExW(root, ctypes.byref(free), ctypes.byref(total), None):
                out.append({'drive': letter + ':', 'free': free.value, 'total': total.value})
    else:
        u = shutil.disk_usage('/')
        out.append({'drive': '/', 'free': u.free, 'total': u.total})
    return sorted(out, key=lambda d: -d['free'])


def fnum(x, default=0.0):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def safe_name(name):
    name = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '-', str(name)).strip(' .')
    return name[:180] or 'video'


def unique_path(folder, name):
    p = Path(folder) / name
    i = 2
    while p.exists():
        p = Path(folder) / ('%s (%d)%s' % (Path(name).stem, i, Path(name).suffix))
        i += 1
    return p


def show_in_folder(path):
    path = Path(path)
    if os.name == 'nt':
        if path.is_file():
            subprocess.Popen('explorer /select,"%s"' % path)
        else:
            os.startfile(str(path if path.exists() else path.parent))  # noqa: S606
    else:
        webbrowser.open(path.parent.as_uri() if path.is_file() else path.as_uri())


# ---------- Encoder / Grafikkarten ----------
FFMPEG_IGPU = [None]   # Kopie von ffmpeg.exe, die Windows auf die zweite (integrierte) Grafikkarte schickt
WORKERS = []           # Arbeiter: Prozessor + bis zu 2 Grafikkarten
HW2 = {}               # Encoder auf der zweiten Grafikkarte -> funktioniert?
SUFFIX = {'amd': 'amf', 'nvidia': 'nvenc', 'intel': 'qsv'}


def gpu_info(name, vram=0):
    n = name.lower()
    vendor = 'nvidia' if re.search(r'nvidia|geforce|rtx|gtx|quadro', n) else 'amd' if re.search(r'amd|radeon', n) else \
        'intel' if 'intel' in n else 'andere'
    igpu = bool(re.search(r'\d{3}m\b|radeon\(tm\) graphics|vega \d+|uhd|iris|hd graphics', n))
    dgpu = bool(re.search(r'\brx\s?\d|geforce|rtx|gtx|quadro|radeon pro|\barc\b|titan', n)) or (vram >= 3.5 and not igpu)
    return {'name': name, 'vram': vram, 'vendor': vendor, 'kind': 'dgpu' if dgpu else 'igpu'}


def detect_gpus():
    found = []
    if os.name == 'nt':
        try:
            import winreg
            root = r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}'
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, root) as k:
                for i in range(64):
                    try:
                        sub = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    if not sub.isdigit():
                        continue
                    try:
                        with winreg.OpenKey(k, sub) as d:
                            name = str(winreg.QueryValueEx(d, 'DriverDesc')[0])
                            mem = 0
                            for val in ('HardwareInformation.qwMemorySize', 'HardwareInformation.MemorySize'):
                                try:
                                    v = winreg.QueryValueEx(d, val)[0]
                                    v = int.from_bytes(v[:8], 'little') if isinstance(v, (bytes, bytearray)) else int(v)
                                    mem = max(mem, v)
                                except (OSError, ValueError):
                                    pass
                    except OSError:
                        continue
                    if not re.search(r'basic display|basic render|remote|virtual|parsec|citrix|dameware', name, re.I):
                        found.append(gpu_info(name, round(mem / 1024 ** 3, 1)))
        except Exception:  # noqa: BLE001
            pass
    found.sort(key=lambda g: (g['kind'] != 'dgpu', -g['vram']))
    GPU[:] = found


def set_gpu_pref(exe, pref):
    """Windows-Grafikeinstellung pro Programm: 2 = Hochleistung (eigene Grafikkarte), 1 = Energiesparen (Prozessor-Grafik)."""
    if os.name != 'nt' or not exe:
        return
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\DirectX\UserGpuPreferences') as k:
            winreg.SetValueEx(k, str(Path(exe).resolve()), 0, winreg.REG_SZ, 'GpuPreference=%d;' % pref)
    except OSError:
        pass


def prepare_gpu_exes():
    if os.name != 'nt' or not FFMPEG:
        return
    set_gpu_pref(FFMPEG, 2)
    if len(GPU) < 2:
        return
    dst = Path(FFMPEG).with_name('ffmpeg-igpu.exe')
    try:
        if not dst.is_file() or dst.stat().st_size != Path(FFMPEG).stat().st_size:
            shutil.copy2(FFMPEG, dst)
        FFMPEG_IGPU[0] = str(dst)
        set_gpu_pref(dst, 1)
    except OSError:
        FFMPEG_IGPU[0] = None


def webview_exes():
    """Pfade von msedgewebview2.exe (WebView2-Laufzeit, zeichnet die Oberfläche)."""
    out = []
    if os.name != 'nt':
        return out
    import winreg
    key = r'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    for root, k in ((winreg.HKEY_LOCAL_MACHINE, key), (winreg.HKEY_CURRENT_USER, key.replace('WOW6432Node\\', ''))):
        try:
            with winreg.OpenKey(root, k) as h:
                loc = winreg.QueryValueEx(h, 'location')[0]
                pv = winreg.QueryValueEx(h, 'pv')[0]
            exe = Path(loc) / pv / 'msedgewebview2.exe'
            if exe.is_file():
                out.append(str(exe))
        except OSError:
            pass
    for base in (Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)')) / 'Microsoft' / 'EdgeWebView' / 'Application',):
        try:
            for exe in base.glob('*/msedgewebview2.exe'):
                if str(exe) not in out:
                    out.append(str(exe))
        except OSError:
            pass
    return out


def webview_on_igpu(on):
    """Windows-Grafikeinstellung: Oberfläche auf der Prozessor-Grafik (760M) zeichnen (1 = Energiesparen) bzw. zurück auf Standard."""
    for exe in webview_exes():
        try:
            if on:
                set_gpu_pref(exe, 1)
            else:
                import winreg
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\DirectX\UserGpuPreferences', 0, winreg.KEY_SET_VALUE) as h:
                    winreg.DeleteValue(h, exe)
        except OSError:
            pass


def enc_works(exe, enc):
    try:
        r = run([exe, '-hide_banner', '-v', 'error', '-f', 'lavfi', '-i', 'color=black:s=256x256:d=0.2', '-frames:v', '2',
                 '-c:v', enc, '-f', 'null', '-'], timeout=25)
        return r.returncode == 0
    except Exception:  # noqa: BLE001
        return False


def hw_check():
    try:
        detect_gpus()
        prepare_gpu_exes()
        listed = run([FFMPEG, '-hide_banner', '-encoders'], timeout=30).stdout.decode('utf-8', 'replace') if FFMPEG else ''
        filt = run([FFMPEG, '-hide_banner', '-filters'], timeout=30).stdout.decode('utf-8', 'replace') if FFMPEG else ''
        FILTERS['libvmaf'] = ' libvmaf ' in filt
        FILTERS['zscale'] = ' zscale ' in filt
        for enc in ('libx264', 'libx265') + HW_ENCODERS:
            if (' ' + enc + ' ') not in listed:
                HW[enc] = False
            elif enc.startswith('lib'):
                HW[enc] = True
            else:
                HW[enc] = enc_works(FFMPEG, enc)
        ws = [{'slot': 'cpu', 'name': 'Prozessor', 'kind': 'cpu', 'vendor': '', 'enc': {'h264': 'libx264', 'h265': 'libx265'},
               'ok': bool(HW.get('libx265'))}]
        for i, g in enumerate(GPU[:2]):
            suf = SUFFIX.get(g['vendor'])
            if not suf:
                continue
            enc = {'h264': 'h264_' + suf, 'h265': 'hevc_' + suf}
            if i == 0:
                ok = HW.get(enc['h265']) or HW.get(enc['h264'])
            else:
                exe = FFMPEG_IGPU[0]
                for e in enc.values():
                    HW2[e] = bool(exe) and enc_works(exe, e)
                ok = HW2.get(enc['h265']) or HW2.get(enc['h264'])
            ws.append({'slot': 'gpu%d' % (i + 1), 'name': g['name'], 'kind': g['kind'], 'vendor': g['vendor'], 'enc': enc, 'ok': bool(ok),
                       'hevc': bool((HW if i == 0 else HW2).get(enc['h265']))})
        if os.environ.get('BVC_FAKE_GPU'):    # nur zum Testen ohne Grafikkarte
            for i, n in enumerate(('Test Radeon RX 7700 XT', 'Test Radeon 760M Graphics')):
                ws.append({'slot': 'gpu%d' % (i + 1), 'name': n, 'kind': 'dgpu' if i == 0 else 'igpu', 'vendor': 'amd',
                           'enc': {'h264': 'libx264', 'h265': 'libx265'}, 'ok': True, 'hevc': True})
        WORKERS[:] = ws
    finally:
        HW_DONE.set()


# ---------- Dateien prüfen (ffprobe) ----------
def lang2(tag):
    t = (tag or 'und').lower()
    return LANG3.get(t, t[:2] if t not in ('und', '') else 'und')


def layout(st):
    ch = int(st.get('channels') or 2)
    return {1: '1.0', 2: '2.0', 3: '2.1', 6: '5.1', 7: '6.1', 8: '7.1'}.get(ch, '%d.0' % ch)


def stream_kbps(st, fallback):
    b = st.get('bit_rate') or (st.get('tags') or {}).get('BPS') or (st.get('tags') or {}).get('BPS-eng')
    v = fnum(b) / 1000
    return int(v) if v > 0 else fallback


def probe(path):
    """Liest Auflösung, Länge, Bildrate, HDR, Ton- und Untertitelspuren, Kapitel. Wirft ValueError bei kaputten Dateien."""
    r = run([FFPROBE, '-v', 'error', '-print_format', 'json', '-show_format', '-show_streams', '-show_chapters', str(path)], timeout=60)
    if r.returncode != 0:
        raise ValueError('Datei lässt sich nicht lesen – vermutlich beschädigt oder unvollständig')
    d = json.loads(r.stdout.decode('utf-8', 'replace') or '{}')
    fmt = d.get('format') or {}
    streams = d.get('streams') or []
    v = next((s for s in streams if s.get('codec_type') == 'video' and not (s.get('disposition') or {}).get('attached_pic')), None)
    if not v:
        raise ValueError('Kein Bild in der Datei gefunden')
    dur = fnum(fmt.get('duration')) or fnum(v.get('duration'))
    num, _, den = (v.get('avg_frame_rate') or v.get('r_frame_rate') or '25/1').partition('/')
    fps = round(fnum(num) / fnum(den, 1), 3) if fnum(den, 1) else 25
    if not 1 <= fps <= 300:
        fps = 25.0
    trc = (v.get('color_transfer') or '').lower()
    side = json.dumps(v.get('side_data_list') or [])
    hdr = trc in ('smpte2084', 'arib-std-b67') or 'DOVI' in side or 'Dolby Vision' in side
    w, h = int(v.get('width') or 0), int(v.get('height') or 0)
    sar = v.get('sample_aspect_ratio') or '1:1'
    try:
        sn, sd = [int(x) for x in sar.split(':')]
        if sn and sd and sn != sd:
            w = int(round(w * sn / sd / 2)) * 2       # anamorph (z. B. DVD) -> echte Bildbreite
    except ValueError:
        pass
    audio, subs = [], []
    for s in streams:
        tags = s.get('tags') or {}
        title = (tags.get('title') or '').lower()
        disp = s.get('disposition') or {}
        if s.get('codec_type') == 'audio':
            ch = layout(s)
            fb = 192 if fnum(ch) <= 2.1 else 640
            audio.append({'ai': len(audio), 'lang': lang2(tags.get('language')), 'codec': (s.get('profile') if s.get('codec_name') == 'dts' and s.get('profile') else
                                                                    s.get('codec_name') or '?').upper().replace('_', ' '),
                          'ch': ch, 'kbps': stream_kbps(s, fb), 'comment': bool(re.search(r'comment|kommentar', title)) or bool(disp.get('comment')),
                          'title': tags.get('title') or ''})
        elif s.get('codec_type') == 'subtitle':
            subs.append({'lang': lang2(tags.get('language')), 'codec': s.get('codec_name') or '?', 'forced': bool(disp.get('forced')) or 'forced' in title,
                         'sdh': bool(disp.get('hearing_impaired')) or 'sdh' in title, 'title': tags.get('title') or ''})
    vcodec = v.get('codec_name') or '?'
    ext = Path(path).suffix.lower()
    acodecs = {s.get('codec_name') for s in streams if s.get('codec_type') == 'audio'}
    direct = (vcodec in ('h264', 'vp9', 'av1') and (v.get('pix_fmt') or '') in ('yuv420p', 'yuvj420p') and ext in ('.mp4', '.m4v', '.mov', '.webm')
              and acodecs <= {'aac', 'mp3', 'opus', 'vorbis'})
    return {'w': w, 'h': h, 'dur': round(dur, 3), 'fps': fps, 'hdr': hdr, 'vcodec': vcodec, 'pix': v.get('pix_fmt') or '',
            'bits': 10 if '10' in (v.get('pix_fmt') or '') else 8, 'direct': direct, 'trc': trc, 'vkbps': stream_kbps(v, 0), 'vprof': str(v.get('profile') or ''), 'vlevel': int(v.get('level') or 0) if str(v.get('level') or '').lstrip('-').isdigit() else 0,
            'akbps': sum(a['kbps'] for a in audio),
            'tracks': {'audio': audio, 'subs': subs, 'chapters': len(d.get('chapters') or [])}}


def echo_check(path, novid=False):
    """Prüft die fertige Datei: Bild H.265 Main 8 Bit, ALLE Tonspuren AAC-LC 2 Kanäle 48 kHz. Leer = in Ordnung, sonst der Grund."""
    r = run([FFPROBE, '-v', 'error', '-print_format', 'json', '-show_streams', str(path)], timeout=60)
    if r.returncode != 0:
        return 'Datei nicht lesbar'
    st = json.loads(r.stdout.decode('utf-8', 'replace') or '{}').get('streams') or []
    v = next((s for s in st if s.get('codec_type') == 'video' and not (s.get('disposition') or {}).get('attached_pic')), None)
    if novid:                              # Bild wurde bewusst unverändert übernommen (zu schlecht zum Umrechnen) – nur Ton prüfen
        v = None
    elif not v or v.get('codec_name') != 'hevc':
        return 'Bild ist nicht H.265'
    if v and (str(v.get('profile') or '').lower() != 'main' or (v.get('pix_fmt') or '') != 'yuv420p'):
        return 'Bild ist nicht Main / 8 Bit'
    for a in [s for s in st if s.get('codec_type') == 'audio']:
        if a.get('codec_name') != 'aac' or str(a.get('profile') or 'LC') != 'LC' or int(a.get('channels') or 0) != 2 or str(a.get('sample_rate')) != '48000':
            return 'Ton ist nicht AAC Stereo 48 kHz'
    return ''


def tail_check(path, dur):
    """Kurzer Prüflauf: lassen sich die letzten Sekunden dekodieren? (findet abgebrochene Downloads)"""
    if dur <= 0:
        return 'Länge unbekannt – Datei ist vermutlich unvollständig'
    try:
        r = run([FFMPEG, '-hide_banner', '-v', 'error', '-ss', str(max(0, dur - 4)), '-i', str(path), '-t', '3', '-map', '0:v:0',
                 '-f', 'null', '-'], timeout=60)
    except subprocess.TimeoutExpired:
        return None
    err = r.stderr.decode('utf-8', 'replace')
    if r.returncode != 0 or len(re.findall(r'(?i)invalid data|corrupt|error while decoding|truncat', err)) >= 3:
        return 'Ende der Datei lässt sich nicht lesen – vermutlich abgebrochen oder beschädigt'
    return None



PROBE_FILE = HOME / 'probecache.json'
PROBE_LOCK = threading.Lock()
PROBE_C = None


def probe_cached(path):
    """Wie probe(), merkt sich das Ergebnis (Größe + Datum gleich = schon geprüft, z. B. vom Format-Scan)."""
    global PROBE_C
    with PROBE_LOCK:
        if PROBE_C is None:
            try:
                PROBE_C = json.loads(PROBE_FILE.read_text(encoding='utf-8'))
                if not isinstance(PROBE_C, dict):
                    PROBE_C = {}
            except (OSError, ValueError):
                PROBE_C = {}
    try:
        k = fkey(str(path))
    except OSError:
        return probe(path)
    e = PROBE_C.get(k)
    if e and 'vlevel' in e:            # 3.0.7: alte Einträge ohne Profil/Level neu lesen
        return dict(e)
    e = fmt_as_probe(k)
    if e:
        return e
    e = probe(path)
    with PROBE_LOCK:
        PROBE_C[k] = e
        if len(PROBE_C) > 30000:
            PROBE_C = dict(list(PROBE_C.items())[-25000:])
        PROBE_C['_dirty'] = 1
    return dict(e)


FMT_MEM = None


def fmt_as_probe(k):
    """Ergebnis aus dem Format-Scan (fmtcache.json) als probe-Ergebnis – kein erneutes Lesen vom NAS."""
    global FMT_MEM
    if FMT_MEM is None:
        try:
            FMT_MEM = json.loads(FMT_FILE.read_text(encoding='utf-8'))
        except (OSError, ValueError, NameError):
            FMT_MEM = {}
    i = FMT_MEM.get(k) if isinstance(FMT_MEM, dict) else None
    if not i or i.get('err') or not i.get('w') or 'vlevel' not in i:
        return None
    pix = i.get('pix') or ''
    tr = i.get('tracks') or {}
    au = [{'ai': n, 'lang': '', 'codec': a.get('codec') or '?', 'ch': a.get('ch') or 2, 'kbps': a.get('kbps') or 0, 'comment': False, 'title': ''}
          for n, a in enumerate(tr.get('audio') or [])]
    su = [{'lang': '', 'codec': x.get('codec') or '?', 'forced': False, 'sdh': False, 'title': ''} for x in (tr.get('subs') or [])]
    return {'w': i['w'], 'h': i.get('h') or 0, 'dur': i.get('dur') or 0, 'fps': 0, 'hdr': i.get('hdr'), 'vcodec': i.get('vcodec') or '', 'pix': pix,
            'bits': 10 if '10' in pix else 8, 'direct': False, 'trc': i.get('trc') or '', 'vkbps': i.get('vkbps') or 0, 'vprof': i.get('vprof') or '', 'vlevel': i.get('vlevel') or 0,
            'akbps': i.get('akbps') or sum(a['kbps'] for a in au), 'tracks': {'audio': au, 'subs': su, 'chapters': 0}}


def probe_save():
    with PROBE_LOCK:
        if not PROBE_C or not PROBE_C.pop('_dirty', None):
            return
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            tmp = PROBE_FILE.with_suffix('.tmp')
            tmp.write_text(json.dumps(PROBE_C, ensure_ascii=False), encoding='utf-8')
            os.replace(tmp, PROBE_FILE)
        except OSError:
            pass

def file_entry(path, quick=False):
    path = Path(path)
    fid = hashlib.sha1(str(path).encode('utf-8', 'replace')).hexdigest()[:12]
    e = {'id': fid, 'path': str(path), 'name': path.name, 'size': 0}
    try:
        e['size'] = path.stat().st_size
        if not e['size']:
            raise ValueError('Datei ist leer (0 Byte)')
        e.update(probe_cached(path) if quick else probe(path))
        bad = None if quick else tail_check(path, e['dur'])
        if bad:
            e['bad'] = bad
    except subprocess.TimeoutExpired:
        e['bad'] = 'Prüfung dauerte zu lange'
    except (ValueError, OSError) as ex:
        e['bad'] = str(ex)
    FILES[fid] = e
    return e


# Ordner hineingezogen: nur der Hauptfilm. Beispiel-/Extra-Dateien (Sample, Trailer, Extras …) werden ignoriert.
EXTRA_DIRS = {'sample', 'samples', 'extras', 'extra', 'featurettes', 'featurette', 'trailers', 'trailer', 'behind the scenes',
              'deleted scenes', 'bonus', 'bonus features', 'interviews', 'scenes', 'shorts', 'proof', 'proofs'}
EXTRA_RX = re.compile(r'(?:^|[^a-z0-9])(sample|trailer|teaser|featurette|behind[ ._-]?the[ ._-]?scenes|making[ ._-]?of|deleted[ ._-]?scenes?)(?:[^a-z0-9]|$)', re.I)
LAST_IGN = {'n': 0}


def expand(paths, limit=5000):
    out, ign = [], 0
    for p in paths:
        p = Path(p)
        if p.is_dir():
            for root, dirs, files in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP_DIRS and d.lower() not in EXTRA_DIRS)
                vids = [f for f in sorted(files) if Path(f).suffix.lower() in VIDEXT]
                keep = []
                for f in vids:
                    if EXTRA_RX.search(Path(f).stem):
                        ign += 1
                    else:
                        keep.append(f)
                if len(keep) > 1:   # Beispiel ohne „sample“ im Namen: viel kleiner als der größte Film im selben Ordner
                    try:
                        sz = {f: (Path(root) / f).stat().st_size for f in keep}
                        big = max(sz.values())
                        small = [f for f in keep if sz[f] < big * 0.15 and sz[f] < 150 * 1024 * 1024]
                        if small and len(small) < len(keep):
                            ign += len(small)
                            keep = [f for f in keep if f not in small]
                    except OSError:
                        pass
                for f in keep:
                    out.append(Path(root) / f)
                    if len(out) >= limit:
                        LAST_IGN['n'] = ign
                        return out
        elif p.is_file() and p.suffix.lower() in VIDEXT:
            out.append(p)
    LAST_IGN['n'] = ign
    return out


def add_files(paths):
    files = expand(paths)
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        return list(ex.map(file_entry, files))


def task_add(tid, paths):
    """Viele Dateien prüfen (z. B. 300 Filme von der NAS) – mit Fortschritt, Ergebnisse kommen nach und nach."""
    T = TASKS[tid]
    T['phase'] = 'Suche Videodateien …'
    files = expand(paths)
    res = T['result'] = {'files': [], 'total': len(files), 'ignored': LAST_IGN['n']}
    done = [0]
    lock = threading.Lock()

    def one(f):
        if T.get('cancel'):
            return
        e = file_entry(f, quick=True)
        with lock:
            res['files'].append(e)
            done[0] += 1
            T['pct'] = round(done[0] / max(1, len(files)) * 100)
            T['phase'] = '%d von %d · %s' % (done[0], len(files), Path(f).name)
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        list(ex.map(one, files))
    probe_save()
    if T.get('cancel'):
        raise Abort()
    T['pct'], T['state'] = 100, 'fertig'


# ---------- Format-Prüfung im Ordner-Abgleich (8 Bit + AAC) ----------
FMT_FILE = HOME / 'fmtcache.json'
FMT_LOCK = threading.Lock()


def task_fmt(tid, paths):
    """Liest bei vielen Dateien nur Codec, Bit-Tiefe und Ton. Gemerkt, solange Größe + Datum gleich bleiben."""
    T = TASKS[tid]
    res = T['result'] = {}
    try:
        cache = json.loads(FMT_FILE.read_text(encoding='utf-8'))
        if not isinstance(cache, dict):
            cache = {}
    except (OSError, ValueError):
        cache = {}
    done = [0]

    def save():
        global FMT_MEM
        FMT_MEM = None
        probe_save()
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            tmp = FMT_FILE.with_suffix('.tmp')
            tmp.write_text(json.dumps(dict(list(cache.items())[-30000:]), ensure_ascii=False), encoding='utf-8')
            os.replace(tmp, FMT_FILE)
        except OSError:
            pass

    def one(p):
        if T.get('cancel'):
            return
        try:
            k = net_retry(fkey, p, T=T)
            info = cache.get(k)
            if info and not info.get('err') and 'vlevel' not in info:   # 3.0.7: ältere Einträge ohne Profil/Level neu lesen
                info = None
            if not info:
                try:
                    e = probe_cached(p)
                except (ValueError, subprocess.TimeoutExpired) as ex:
                    os.stat(p)                   # Datei noch erreichbar? Dann ist sie wirklich nicht lesbar
                    info = {'err': str(ex) if isinstance(ex, ValueError) else 'Prüfung dauerte zu lange'}
                else:
                    info = {x: e.get(x) for x in ('w', 'h', 'dur', 'hdr', 'trc', 'vcodec', 'pix', 'vkbps', 'akbps', 'vprof', 'vlevel')}
                    info['tracks'] = {'audio': [{x: a.get(x) for x in ('codec', 'ch', 'kbps')} for a in e['tracks']['audio']],
                                      'subs': [{'codec': s.get('codec')} for s in e['tracks']['subs']]}
                    with FMT_LOCK:
                        cache[k] = info
        except NetGone:
            info = {'err': 'Netzwerk/NAS nicht erreichbar', 'net': True}
        except OSError as ex:
            info = {'err': str(ex), 'net': True}
        with FMT_LOCK:
            res[p] = info
            done[0] += 1
            T['pct'] = round(done[0] / max(1, len(paths)) * 100)
            T['phase'] = '%d von %d · %s' % (done[0], len(paths), Path(p).name)
            if done[0] % 100 == 0:
                save()
    try:
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            list(ex.map(one, paths))
    finally:
        with FMT_LOCK:
            save()
    if T.get('cancel'):
        raise Abort()
    T['pct'], T['state'] = 100, 'fertig'


def fpath(fid):
    e = FILES.get(fid)
    if not e:
        raise ValueError('Datei unbekannt – bitte neu hinzufügen')
    return e


# ---------- Umwandeln ----------
PLACE = {'{NULL}': 'NUL' if os.name == 'nt' else '/dev/null', '{PASSLOG}': 'ffpass'}
ALLOWED_OUT = {'.mkv', '.mp4', '.mov'}


# ---------- Ton-Aufbereiter: Stimmen verständlicher, jeder Film gleich laut ----------
SND_LAYOUT = {'1.0': 'mono', '2.0': 'stereo', '2.1': '2.1', '5.1': '5.1', '6.1': '6.1', '7.1': '7.1'}
SND_CENTER = {'5.1': 'FL|FR|FC|LFE|BL|BR', '7.1': 'FL|FR|FC|LFE|BL|BR|SL|SR'}
SND_VOICE = {'light': (1.41, 3), 'strong': (2.0, 5)}      # Center-Verstärkung (≈ +3/+6 dB), Präsenz-Anhebung Stereo in dB
SND_LOUD = {'tv': 'I=-23:TP=-2:LRA=14', 'loud': 'I=-18:TP=-1.5:LRA=11'}


SND_TARGET = {'tv': (-23.0, 0.79), 'loud': (-18.0, 0.84)}   # Ziel-Lautheit LUFS, Spitzen-Grenze (≈ -2 / -1,5 dB)


def snd_filter(ch='2.0', voice='off', loud='off', night=False, gain=None):
    """FFmpeg-Tonfilter. Stimme: bei 5.1/7.1 wird der Center-Kanal (Dialoge) lauter, bei Stereo die Sprach-Frequenzen.
    Nachtmodus: leise Stellen lauter, laute leiser. Lautstärke: EBU R128 (loudnorm) – jeder Film klingt gleich laut."""
    ch = str(ch)
    f = []
    if voice in SND_VOICE:
        g, db = SND_VOICE[voice]
        if ch in SND_CENTER:
            names = SND_CENTER[ch].split('|')
            f.append('aformat=sample_fmts=fltp:channel_layouts=%s' % ch)
            f.append('pan=%s|' % ch + '|'.join('%s=%s%s' % (c, ('%.2f*' % g) if c == 'FC' else '', c) for c in names))
        else:
            f.append('highpass=f=70,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=2600:t=q:w=1.2:g=%d' % db)
    if night:
        f.append('acompressor=threshold=-28dB:ratio=3:attack=15:release=250:makeup=2')
    if loud in SND_LOUD and gain is not None:
        # schnell: vorher gemessen -> nur fest lauter/leiser + Spitzen-Begrenzer (statt dem langsamen loudnorm)
        f.append('volume=%.2fdB' % max(-30.0, min(30.0, gain)))
        f.append('alimiter=limit=%.2f:level=false' % SND_TARGET[loud][1])
    elif loud in SND_LOUD:
        f.append('loudnorm=%s' % SND_LOUD[loud])
        f.append('aresample=48000')
    elif f:
        f.append('alimiter=limit=0.95:level=false')
    return ','.join(f) or 'anull'


SND_RE = re.compile(r'\{SND:([0-9.]{3}):(off|light|strong):(off|tv|loud):([01])(?::(\d+))?\}')


def snd_measure(src, idx, ch, voice, night, dur=0):
    """Bei langen Filmen nur 12 verteilte Stücke à 40 s messen (liest ca. 1/10 der Datei – wichtig fürs NAS),
    sonst die ganze Spur. Ergebnis als Energie-Mittel (wie LUFS)."""
    if dur and dur > 1200:
        vals = []
        for k in range(12):
            t = dur * (k + 0.5) / 12 - 20
            v = snd_measure_part(src, idx, ch, voice, night, max(0, t), 40)
            if v is not None and v > -70:
                vals.append(v)
        if vals:
            import math
            return 10 * math.log10(sum(10 ** (v / 10) for v in vals) / len(vals))
    return snd_measure_part(src, idx, ch, voice, night)


def snd_measure_part(src, idx, ch, voice, night, t=None, length=None):
    """Lautheit (LUFS) einer Tonspur messen – nach Stimme/Nachtmodus, wie sie später klingt. Schnell (ca. 1 Min. für 2 h)."""
    pre = snd_filter(ch, voice, 'off', night)
    pre = '' if pre == 'anull' else pre.replace(',alimiter=limit=0.95:level=false', '') + ','
    cut = ['-ss', '%.2f' % t, '-t', '%.2f' % length] if t is not None else []
    r = run([FFMPEG, '-hide_banner', '-nostats'] + cut + ['-i', str(src), '-map', '0:a:%d' % idx, '-vn', '-sn', '-dn', '-af',
             pre + 'ebur128=framelog=quiet', '-f', 'null', '-'], timeout=3600)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr.decode('utf-8', 'replace'))
    return float(m[-1]) if m else None


def snd_prepare(j):
    """Vor dem Umwandeln: alle Tonspuren mit „gleich laut“ einmal messen -> feste Verstärkung je Spur."""
    gains = {}
    for args in j['passes']:
        for a in args:
            m = SND_RE.fullmatch(str(a))
            if not m or m.group(3) == 'off' or m.group(5) is None or m.group(0) in gains:
                continue
            if j.get('cancel'):
                return gains
            j['phase'] = 'Messe Lautstärke …'
            try:
                lufs = snd_measure(j['src'], int(m.group(5)), m.group(1), m.group(2), m.group(4) == '1', j.get('dur') or 0)
            except Exception:  # noqa: BLE001
                lufs = None
            if lufs is not None and lufs > -70:
                gains[m.group(0)] = SND_TARGET[m.group(3)][0] - lufs
    j['phase'] = ''
    return gains


def fill_args(args, src, out, gains=None):
    res = []
    for a in args:
        a = str(a)
        m = SND_RE.fullmatch(a)
        if m:
            res.append(snd_filter(m.group(1), m.group(2), m.group(3), m.group(4) == '1', (gains or {}).get(a)))
            continue
        if a == '{IN}':
            a = src
        elif a == '{OUT}':
            a = out
        else:
            for k, v in PLACE.items():
                a = a.replace(k, v)
        res.append(a)
    return res


def new_job(item):
    e = fpath(item['id'])
    passes = item.get('passes') or []
    if not passes or not all(isinstance(p, list) for p in passes):
        raise ValueError('Keine Einstellungen übergeben')
    name = safe_name(Path(item.get('outname') or e['name']).name)
    if Path(name).suffix.lower() not in ALLOWED_OUT:
        name += '.mkv'
    folder = Path(e['path']).parent if item.get('beside') else Path(item.get('outdir') or outdir())
    try:                                  # Neben dem Original: nie die Quelle überschreiben
        if str(folder / name).lower().replace('/', '\\') == str(e['path']).lower().replace('/', '\\'):
            name = Path(name).stem + ' (2)' + Path(name).suffix
    except (OSError, ValueError):
        pass
    jid = secrets.token_hex(6)
    slot = item.get('slot') if item.get('slot') in ('cpu', 'gpu1', 'gpu2', 'mini') else 'cpu'
    j = {'id': jid, 'slot': slot, 'fid': e['id'], 'src': e['path'], 'name': e['name'], 'folder': str(folder), 'outname': name, 'passes': passes,
         'dur': e.get('dur') or 0, 'state': 'wartet', 'pct': 0.0, 'fps': 0, 'speed': 0, 'kbps': 0, 'size': 0, 'eta': None,
         'error': '', 'out': '', 'proc': None, 'paused': False, 'cancel': False, 'started': 0, 'pass': 0,
         'held': 0.0, 'hold': '', 'phase': '', 'frames': 0, 'kind': str(item.get('kind') or 'video')[:10], 'echo': bool(item.get('echo')), 'novid': bool(item.get('novid')), 'sdet': str(item.get('sdet') or '')[:120], 'enc': str(item.get('enc') or '')[:20],
         'score': fnum(item.get('score')), 'ssize': e.get('size') or 0, 'after': bool(item.get('after'))}
    with QLOCK:
        JOBS[jid] = j
        QUEUE.append(jid)
    QEVENT.set()
    return j


NET = {'kind': '', 'sig': 0, 'name': ''}


def net_info():
    """WLAN oder Kabel + Signalstärke (netsh)."""
    try:
        r = run(['netsh', 'wlan', 'show', 'interfaces'], timeout=8)
        t = r.stdout if isinstance(r.stdout, str) else (r.stdout or b'').decode('cp850', 'replace')
        st = re.search(r'^\s*(Status|State)\s*:\s*(\S+)', t, re.M)
        sig = re.search(r'^\s*Signal\s*:\s*(\d+)', t, re.M)
        ssid = re.search(r'^\s*SSID\s*:\s*(.+)$', t, re.M)
        if st and st.group(2).lower() in ('verbunden', 'connected') and sig:
            return {'kind': 'WLAN', 'sig': int(sig.group(1)), 'name': (ssid.group(1).strip() if ssid else '')}
    except Exception:  # noqa: BLE001
        pass
    return {'kind': 'Kabel', 'sig': 0, 'name': ''}


def net_loop():
    """Alle 3 s: wie viel liest/schreibt jede laufende Umwandlung (über Netzwerk = NAS) – für die Netzwerk-Meldungen."""
    import ctypes

    class IOC(ctypes.Structure):
        _fields_ = [(n, ctypes.c_ulonglong) for n in ('ro', 'wo', 'oo', 'rb', 'wb', 'ob')]
    k = ctypes.windll.kernel32
    last, tick = {}, 0
    while True:
        time.sleep(3)
        tick += 1
        if tick % 10 == 1 and any(j.get('state') == 'läuft' for j in JOBS.values()):
            NET.update(net_info())
        now = time.time()
        for j in list(JOBS.values()):
            p = j.get('proc')
            if j.get('state') != 'läuft' or p is None:
                last.pop(j['id'], None)
                continue
            c = IOC()
            try:
                if not k.GetProcessIoCounters(ctypes.c_void_p(int(p._handle)), ctypes.byref(c)):
                    continue
            except Exception:  # noqa: BLE001
                continue
            o = last.get(j['id'])
            last[j['id']] = (now, c.rb, c.wb, p.pid)
            if o and o[3] == p.pid and now > o[0]:
                j['nrd'] = round(max(0, c.rb - o[1]) / (now - o[0]) / 1048576, 2)
                j['nwr'] = round(max(0, c.wb - o[2]) / (now - o[0]) / 1048576, 2)


def job_view(j):
    return {k: v for k, v in j.items() if k not in ('proc', 'passes')}


def suspend(proc, on):
    if not proc or proc.poll() is not None:
        return
    if os.name == 'nt':
        import ctypes
        h = ctypes.windll.kernel32.OpenProcess(0x0800, False, proc.pid)   # PROCESS_SUSPEND_RESUME
        if h:
            (ctypes.windll.ntdll.NtSuspendProcess if on else ctypes.windll.ntdll.NtResumeProcess)(h)
            ctypes.windll.kernel32.CloseHandle(h)
    else:
        os.kill(proc.pid, signal.SIGSTOP if on else signal.SIGCONT)


LOAD_STEPS = (25, 50, 75, 80, 85, 90, 95, 100)


def load_pct():
    try:
        v = int(load_config().get('load', 90))
    except (TypeError, ValueError):
        v = 90
    return v if v in LOAD_STEPS else 90


def apply_limit(p, pct=None, slot='cpu'):
    """Prozessor-Jobs: etwas niedrigere Priorität, damit der PC bedienbar bleibt. Grafikkarten-Jobs: normale Priorität.
    Immer: Windows-Energiesparbremse (EcoQoS/„Effizienzmodus“) für FFmpeg ausschalten – die drosselt Hintergrund-
    Programme ohne Fenster sonst stark (Ursache für sehr langsame Umwandlungen)."""
    if os.name != 'nt' or p is None or p.poll() is not None:
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x0200 | 0x0400, False, p.pid)
        if h:
            k.SetPriorityClass(h, 0x4000 if slot == 'cpu' else 0x20)       # BELOW_NORMAL bzw. NORMAL

            class PPT(ctypes.Structure):
                _fields_ = [('Version', ctypes.c_ulong), ('ControlMask', ctypes.c_ulong), ('StateMask', ctypes.c_ulong)]
            st = PPT(1, 0x1 | 0x4, 0)            # EXECUTION_SPEED + IGNORE_TIMER_RESOLUTION: Drosselung AUS
            k.SetProcessInformation(h, 4, ctypes.byref(st), ctypes.sizeof(st))     # ProcessPowerThrottling
            k.CloseHandle(h)
    except Exception:  # noqa: BLE001
        pass


def plan_conf():
    p = load_config().get('plan') or {}
    return {'idle': bool(p.get('idle')), 'mins': int(fnum(p.get('mins'), 10)) or 10, 'game': bool(p.get('game')), 'night': bool(p.get('night'))}


def fullscreen_app():
    """Läuft gerade ein Spiel/Programm im Vollbild (nicht unser eigenes Fenster)?"""
    if os.name != 'nt':
        return False
    try:
        import ctypes
        st = ctypes.c_int(0)
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(st)) != 0 or st.value not in (2, 3):
            return False
        pid = ctypes.c_ulong(0)
        ctypes.windll.user32.GetWindowThreadProcessId(ctypes.windll.user32.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value != os.getpid()
    except Exception:  # noqa: BLE001
        return False


def plan_state(now=None):
    """Nacht-Planer: (Auslastung in %, Grund für Pause aller Jobs, Grund für Pause der Grafikkarten-Jobs)."""
    pc = plan_conf()
    pct = load_pct()
    hour = (now or time.localtime()).tm_hour
    if pc['night'] and (hour >= 23 or hour < 7):
        pct = 100
    hold_all = hold_gpu = ''
    if pc['idle'] and os.name == 'nt' and idle_seconds() < pc['mins'] * 60:
        hold_all = 'Pause – du benutzt den PC (geht weiter nach %d Min. ohne Eingabe)' % pc['mins']
    if pc['game'] and fullscreen_app():
        hold_gpu = 'Pause – Spiel/Vollbild läuft (Grafikkarte frei)'
    return pct, hold_all, hold_gpu


def throttle_loop():
    """Auslastungsgrenze: alle Kerne werden genutzt, aber FFmpeg macht in jeder Sekunde eine kurze Pause
    (z. B. 90 % = 0,9 s rechnen, 0,1 s Pause). Nacht-Planer: komplette Pause, solange der PC benutzt wird bzw.
    die Grafikkarten-Jobs, solange ein Spiel läuft. Vom Nutzer pausierte Jobs bleiben unberührt."""
    pct, ha, hg, last, tick = 90, '', '', 0, time.time()
    while True:
        try:
            if time.time() - last > 2:
                pct, ha, hg = plan_state()
                last = time.time()
            now = time.time()
            dt, tick = now - tick, now
            run = [j for j in JOBS.values() if j.get('state') == 'läuft' and j.get('proc') is not None]
            free = []
            for j in run:
                j['hold'] = ha or (hg if j.get('slot') in ('gpu1', 'gpu2') else '')
                if j.get('paused') or j['hold']:
                    j['held'] = j.get('held', 0) + dt
                if j['hold'] and not j.get('paused') and not j.get('cancel'):
                    if not j.get('thr'):
                        suspend(j['proc'], True)
                        j['thr'] = True
                elif j.get('slot', 'cpu') == 'cpu':
                    free.append(j)            # Auslastungs-Takt nur für Prozessor-Jobs – Grafikkarten nie anhalten
                elif j.get('thr') and not j.get('paused'):
                    suspend(j['proc'], False)
                    j['thr'] = False
            if pct >= 100 or not free:
                for j in free:
                    if j.get('thr'):
                        suspend(j['proc'], False)
                        j['thr'] = False
                time.sleep(0.5)
                continue
            time.sleep(pct / 100.0)
            for j in free:
                if not j.get('paused') and not j.get('thr') and not j.get('cancel'):
                    suspend(j['proc'], True)
                    j['thr'] = True
            time.sleep(1 - pct / 100.0)
            for j in free:
                if j.get('thr'):
                    suspend(j.get('proc'), False)
                    j['thr'] = False
        except Exception:  # noqa: BLE001
            time.sleep(1)


NET_RX = re.compile(r'input/output error|i/o error|network|netzwerk|connection (reset|refused|timed out)|timed out|broken pipe|'
                    r'host is down|no route to host|stale file handle|winerror (53|59|64|67|121|1231|1232)|'
                    r'semaphore timeout|resource temporarily unavailable|end of file|ssh: |could not resolve|'
                    r'error reading header|invalid data found when processing input', re.I)


def log_line(msg):
    """Netz-Ereignisse kurz mitschreiben (HOME/protokolle/Netz-Protokoll.txt, max. ~1 MB)."""
    try:
        f = HOME / 'protokolle' / 'Netz-Protokoll.txt'
        f.parent.mkdir(parents=True, exist_ok=True)
        if f.exists() and f.stat().st_size > 1_000_000:
            f.write_text('', encoding='utf-8')
        with f.open('a', encoding='utf-8') as fh:
            fh.write(time.strftime('%d.%m.%Y %H:%M:%S') + ' · ' + msg + '\n')
    except OSError:
        pass
    print(msg, flush=True)


def _reach(path, t=8):
    """Ordner erreichbar? (mit Zeitlimit – ein weggebrochenes NAS hängt sonst lange)"""
    box = {}

    def go():
        try:
            box['ok'] = os.path.isdir(path)
        except OSError:
            box['ok'] = False
    th = threading.Thread(target=go, daemon=True)
    th.start()
    th.join(t)
    return bool(box.get('ok'))


def net_ok(j):
    """Sind Quelle, Ziel (und bei Extern der Extern-PC) erreichbar?"""
    try:
        if not _reach(str(Path(j['src']).parent)) or not _reach(str(Path(j['folder']))):
            return False
    except (KeyError, TypeError, ValueError):
        return True
    if j.get('slot') == 'mini':
        return mini_run('true', 12)[0] == 0
    return True


def net_watch(j, p):
    """Wächter während der Umwandlung: bricht das Netz weg, wird FFmpeg angehalten und wartet, bis alles wieder da ist."""
    while p.poll() is None and not j.get('cancel'):
        time.sleep(5)
        if p.poll() is not None or j.get('cancel') or j.get('paused') or net_ok(j):
            continue
        j['netseen'] = True
        sus = j.get('slot') != 'mini' and not j.get('thr')
        if sus:
            suspend(p, True)
        else:
            if j.get('slot') == 'mini':
                try:
                    mini_signal(j, 'STOP')
                except Exception:  # noqa: BLE001
                    pass
        j['state'], j['hold'] = 'wartet-netz', '📡 Netz/NAS weg – angehalten, wartet auf Verbindung'
        log_line('Netz weg – %s angehalten, warte auf Verbindung' % j.get('name'))
        while not j.get('cancel') and p.poll() is None and not net_ok(j):
            time.sleep(5)
        if sus:
            suspend(p, False)
        elif j.get('slot') == 'mini' and p.poll() is None:
            try:
                mini_signal(j, 'CONT')
            except Exception:  # noqa: BLE001
                pass
        if j.get('state') == 'wartet-netz':
            j['state'], j['hold'] = 'läuft', ''
        log_line('Netz wieder da – %s läuft weiter' % j.get('name'))


def net_wait_restart(j):
    """Nach einem Abbruch durch Netzausfall: warten bis Netz/NAS wieder da sind, dann den Film von vorn neu starten (ohne Grenze)."""
    j['state'], j['error'], j['proc'] = 'wartet-netz', '', None
    j['hold'] = '📡 Netz/NAS weg – startet neu, sobald die Verbindung wieder da ist'
    j['netn'] = j.get('netn', 0) + 1

    def loop(jj=j):
        time.sleep(10)
        while not jj.get('cancel') and not net_ok(jj):
            time.sleep(10)
        if jj.get('cancel'):
            jj['state'], jj['hold'] = 'abgebrochen', ''
            return
        jj.update(state='wartet', pct=0, hold='', phase='', netseen=False)
        log_line('Netz wieder da – %s startet neu' % jj.get('name'))
        QEVENT.set()
    threading.Thread(target=loop, daemon=True).start()


def net_failed(j, txt=''):
    """War der Fehler (wahrscheinlich) ein Netzausfall? Dann nicht als Fehler werten, sondern warten + neu starten."""
    if j.get('cancel'):
        return False
    if j.get('netseen') or not net_ok(j):
        return True
    # Netz ist gerade wieder da, Fehlertext klingt aber nach Netz: höchstens 3× ohne gesehenen Ausfall wiederholen
    return bool(NET_RX.search(txt or '')) and j.get('netn', 0) < 3


def run_job(j):
    folder = Path(j['folder'])
    folder.mkdir(parents=True, exist_ok=True)
    final = unique_path(folder, j['outname'])
    tmp = folder / ('%s.teil%s' % (final.stem, final.suffix))
    # 3.0.80: Rest eines früheren Abbruchs (z. B. Netzausfall) wegräumen – geht das nicht (Datei noch gesperrt), anderen Zwischennamen nehmen
    n_alt = 1
    while tmp.exists():
        try:
            tmp.unlink()
            break
        except OSError:
            n_alt += 1
            tmp = folder / ('%s.teil.%d%s' % (final.stem, n_alt, final.suffix))
            if n_alt > 50:
                break
    j['tmp'] = str(tmp)
    work = STAGE / ('job-' + j['id'])
    work.mkdir(parents=True, exist_ok=True)
    j['state'], j['started'] = 'läuft', time.time()
    if j['cancel']:
        j['state'] = 'abgebrochen'
        return
    n = len(j['passes'])
    log = []
    gains = None if j.get('slot') == 'mini' else snd_prepare(j)
    if j['cancel']:
        j['state'] = 'abgebrochen'
        return
    for i, args in enumerate(j['passes']):
        j['pass'] = i + 1
        if j.get('slot') == 'mini':
            try:
                cmd = mini_cmd(j, args, tmp)
            except RuntimeError as e:
                j['error'], j['state'] = str(e), 'fehler'
                return
            p = popen(cmd)
        else:
            exe = FFMPEG_IGPU[0] if j.get('slot') == 'gpu2' and FFMPEG_IGPU[0] else FFMPEG
            cmd = [exe, '-hide_banner', '-nostdin', '-y', '-progress', 'pipe:1', '-nostats'] + fill_args(args, j['src'], str(tmp), gains)
            p = popen(cmd, cwd=str(work))
        j['proc'] = p
        j['lastp'] = time.time()
        apply_limit(p, slot=j.get('slot', 'cpu'))
        threading.Thread(target=net_watch, args=(j, p), daemon=True).start()
        errbuf = []
        threading.Thread(target=lambda: errbuf.extend(p.stderr.read().decode('utf-8', 'replace').splitlines()[-40:]), daemon=True).start()
        cur = {}
        for raw in p.stdout:
            line = raw.decode('utf-8', 'replace').strip()
            if '=' not in line:
                continue
            k, _, v = line.partition('=')
            cur[k] = v
            if k == 'progress':
                j['lastp'] = time.time()
                t = fnum(cur.get('out_time_us') or cur.get('out_time_ms')) / 1e6
                if j['dur']:
                    j['pct'] = round(min(99.9, (i + min(1, t / j['dur'])) / n * 100), 2)
                j['fps'] = fnum(cur.get('fps'))
                j['speed'] = fnum((cur.get('speed') or '0').rstrip('x'))
                j['kbps'] = fnum((cur.get('bitrate') or '0').replace('kbits/s', ''))
                j['size'] = int(fnum(cur.get('total_size')))
                j['frames'] = int(fnum(cur.get('frame')))
                j['t'] = t
                el = time.time() - j['started']
                j['eta'] = round(el / (j['pct'] / 100) - el) if j['pct'] > 0.5 else None
        p.wait()
        stalled = bool(j.pop('stall', False))
        log += errbuf
        if j.get('slot') == 'mini' and j.get('cached') and (j['cancel'] or p.returncode != 0):
            threading.Thread(target=mini_run, args=('rm -f "%s"' % mini_cache_path(j), 20), daemon=True).start()
        if j['cancel']:
            tmp.unlink(missing_ok=True)
            j['state'] = 'abgebrochen'
            return
        if p.returncode != 0:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            txt = '\n'.join(log[-12:])
            if stalled and j.get('stalln', 0) < 3:       # 3.0.85: FFmpeg hing ohne Fortschritt -> wie Netzausfall: warten, dann von vorn
                j['stalln'] = j.get('stalln', 0) + 1
                log_line('%s hing ohne Fortschritt – beendet, wird neu gestartet' % j.get('name'))
                net_wait_restart(j)
                return
            if net_failed(j, txt):
                log_line('Abbruch durch Netzausfall bei %s – warte und starte neu' % j.get('name'))
                net_wait_restart(j)
                return
            hw = any(a in HW_ENCODERS for a in args) and j.get('slot') != 'mini'
            j['error'] = ('Die Grafikkarte konnte dieses Video nicht kodieren – bitte beim Encoder „Software“ wählen.\n' if hw else '') + txt
            j['state'] = 'fehler'
            return
    if j.get('slot') == 'mini' and j.get('ram') and j.get('cached'):
        threading.Thread(target=mini_run, args=('rm -f "%s"' % mini_cache_path(j), 20), daemon=True).start()
    if j.get('slot') == 'mini' and j.get('lout'):
        j.update(state='fertig-lokal', pct=100.0, phase='fertig auf Extern-SSD – kommt aufs NAS, wenn der Stapel fertig ist',
                 final=str(final), work=str(work), secs=round(max(1.0, time.time() - j['started']), 1))
        return
    if j.get('echo'):                     # Echo-Show-Pflicht: H.265 Main 8 Bit + nur AAC-LC Stereo 48 kHz – sonst Fehler
        bad = echo_check(tmp, bool(j.get('novid')))
        if bad:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            j['error'] = 'Die fertige Datei erfüllt das Echo-Show-Format nicht: ' + bad
            j['state'] = 'fehler'
            return
    tmp.replace(final)
    j['out'], j['pct'], j['state'], j['size'] = str(final), 100.0, 'fertig', final.stat().st_size
    j['secs'] = round(max(1.0, time.time() - j['started'] - j.get('held', 0)), 1)
    j['load'] = 100 if plan_state()[0] >= 100 else load_pct()
    shutil.rmtree(work, ignore_errors=True)
    if j.get('kind') != 'compat':        # keine Spar-Statistik: Geräte-Kopien dienen nicht dem Platzsparen
        stats_add(j)
    own_add(final, j.get('src'))
    act_converted(j, final)


# ---------- Film-Protokoll (3.0.25): umgewandelt / gelöscht / wiederhergestellt ----------
ACT_LOG = HOME / 'protokolle' / 'Film-Protokoll.jsonl'
ACT_LOCK = threading.Lock()


def act_log(kind, name, path='', size=0, by='', **extra):
    """Eine Zeile pro Ereignis (JSON) – nie ein Fehler nach außen. kind: umgewandelt | gelöscht | wiederhergestellt."""
    try:
        rec = {'t': int(time.time()), 'kind': kind, 'name': str(name), 'path': str(path), 'size': int(size or 0), 'by': str(by or '')}
        rec.update({k: v for k, v in extra.items() if v not in (None, '')})
        with ACT_LOCK:
            ACT_LOG.parent.mkdir(parents=True, exist_ok=True)
            if ACT_LOG.exists() and ACT_LOG.stat().st_size > 8 * 1024 * 1024:     # alte Hälfte abschneiden
                lines = ACT_LOG.read_text(encoding='utf-8', errors='replace').splitlines()
                ACT_LOG.write_text('\n'.join(lines[len(lines) // 2:]) + '\n', encoding='utf-8')
            with open(ACT_LOG, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
    except Exception:  # noqa: BLE001
        pass


def act_read(limit=3000):
    try:
        lines = ACT_LOG.read_text(encoding='utf-8', errors='replace').splitlines()[-limit:]
    except OSError:
        return []
    out = []
    for ln in lines:
        try:
            out.append(json.loads(ln))
        except ValueError:
            pass
    return out


def act_converted(j, final):
    act_log('umgewandelt', Path(final).name, final, j.get('size'), by=j.get('slot') or 'cpu', src=j.get('src'), srcname=Path(str(j.get('src') or '')).name,
            ssize=j.get('ssize'), secs=j.get('secs'), enc=j.get('enc'), q=j.get('score'), mode=j.get('kind') or 'normal', sd=j.get('sdet'))


# ---------- Spar-Statistik ----------
STATS_FILE = HOME / 'stats.json'
STATS_LOCK = threading.Lock()


def stats_load():
    try:
        d = json.loads(STATS_FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def stats_add(j):
    rec = {'t': int(time.time()), 'name': j['name'], 'src': j.get('ssize') or 0, 'out': j.get('size') or 0, 'secs': j.get('secs') or 0,
           'frames': j.get('frames') or 0, 'dur': j.get('dur') or 0, 'slot': j.get('slot'), 'enc': j.get('enc') or '', 'kind': j.get('kind'),
           'q': j.get('score') or 0, 'load': j.get('load') or 100}
    with STATS_LOCK:
        d = stats_load()
        d.append(rec)
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            STATS_FILE.write_text(json.dumps(d[-5000:], ensure_ascii=False), encoding='utf-8')
        except OSError:
            pass


WGEN = {}          # 3.0.85: Arbeiter-Generation je Slot – ein hängender Arbeiter wird durch einen neuen ersetzt
STALL_POLL = 20
STALL_S = 240      # so lange darf FFmpeg ohne jeden Fortschritt „leben“, bevor es als hängend gilt


def replace_worker(slot):
    """Der Arbeiter steckt fest (z. B. FFmpeg hängt an einer weggebrochenen NAS-Verbindung, nicht beendbar): neuer Arbeiter übernimmt, der alte endet von selbst."""
    WGEN[slot] = WGEN.get(slot, 0) + 1
    log_line('Arbeiter %s hing fest – neuer Arbeiter gestartet' % slot)
    threading.Thread(target=worker, args=(slot, WGEN[slot]), daemon=True).start()


def worker(slot='cpu', gen=0):
    """Ein Arbeiter pro Prozessor / Grafikkarte – so laufen mehrere Videos gleichzeitig."""
    while True:
        if WGEN.get(slot, 0) != gen:
            return
        with QLOCK:
            # 3.0.66: „Ton-Jobs warten auf normale Jobs“ gilt nur auf DEMSELBEN Rechner – ein laufender Extern-Film darf Intern nicht blockieren
            host = (slot == 'mini')
            busy_main = any(JOBS.get(x, {}).get('state') in ('wartet', 'läuft') and not JOBS[x].get('after') and (JOBS[x].get('slot') == 'mini') == host for x in QUEUE) or \
                any(j2.get('state') == 'läuft' and not j2.get('after') and (j2.get('slot') == 'mini') == host for j2 in JOBS.values())
            jid = next((x for x in QUEUE if JOBS.get(x, {}).get('state') == 'wartet' and JOBS[x].get('slot', 'cpu') == slot
                        and not (JOBS[x].get('after') and busy_main)
                        and (slot != 'mini' or mini_may_start(JOBS[x]))
                        and not (slot != 'mini' and intern_hold())), None)
            if jid:
                JOBS[jid]['state'] = 'läuft'
        if not jid:
            QEVENT.wait(1)
            QEVENT.clear()
            continue
        j = JOBS[jid]
        tok = j['tok'] = j.get('tok', 0) + 1
        j['wend'] = False
        j['stuck'] = False
        j.pop('stall', None)
        j['lastp'] = time.time()
        try:
            run_job(j)
        except Exception as e:  # noqa: BLE001
            if j.get('tok') == tok:
                if isinstance(e, OSError) and net_failed(j, str(e)):
                    net_wait_restart(j)
                else:
                    j['state'], j['error'] = 'fehler', str(e)
        if j.get('tok') != tok:          # 3.0.85: dieser Lauf wurde als hängend abgelöst – nichts mehr anfassen
            continue
        j['wend'] = True
        j['proc'] = None
        if j.get('state') == 'fehler' and not j.get('cancel'):
            err_log(j)
        if j.get('rpid'):
            mini_run('rm -f %s' % j['rpid'], 10)
            j['rpid'] = ''
        if j.get('state') == 'fehler' and not j.get('cancel') and j.get('retry', 0) < (1 if j.get('slot') == 'mini' else 2):
            j['retry'] = j.get('retry', 0) + 1
            j['phase'] = '↻ %d. Versuch in 60 s (Netz/NAS kurz weg?)' % (j['retry'] + 1)
            j['state'] = 'wartet-neu'

            def again(jj=j):
                if not jj.get('cancel'):
                    jj.update(state='wartet', error='', pct=0, phase='')
                    QEVENT.set()
            threading.Timer(60, again).start()


ERR_LOG = HOME / 'protokolle' / 'Fehler-Protokoll.txt'


def err_log(j):
    """Jeder Umwandlungs-Fehler kommt automatisch ins Protokoll (Datum · Arbeiter · Datei · Grund)."""
    try:
        ERR_LOG.parent.mkdir(parents=True, exist_ok=True)
        who = {'mini': 'Extern', 'cpu': 'Intern/Prozessor', 'gpu1': 'Intern/Grafik 1', 'gpu2': 'Intern/Grafik 2'}.get(j.get('slot'), j.get('slot') or '?')
        line = '%s · %s · %s\n    Grund: %s\n' % (time.strftime('%d.%m.%Y %H:%M:%S'), who, j.get('src') or j.get('name'),
                                                  ' '.join(str(j.get('error') or 'unbekannt').split())[:800])
        with open(ERR_LOG, 'a', encoding='utf-8') as f:
            f.write(line)
        if ERR_LOG.stat().st_size > 2_000_000:          # nicht endlos wachsen lassen
            t = ERR_LOG.read_text(encoding='utf-8', errors='replace')
            ERR_LOG.write_text(t[-1_000_000:], encoding='utf-8')
    except OSError:
        pass


# ---------- Mini-PC (Linux-Rechner im Kabelnetz; Arbeit per SSH, Filme liegen auf dem NAS) ----------
MINI = {'ok': False, 'info': {}, 'err': '', 'at': 0.0, 'stats': {}}


def mini_migrate_cinema():
    """2.14.9 (Nutzerwunsch): Extern darf nur in \\\\MYCLOUDEX2ULTRA\\Public\\FULL HD CINEMA."""
    try:
        cf = load_config()
        if cf.get('cinemafix'):
            return
        c = dict(cf.get('mini') or {})
        mp = c.get('map') or []
        nm = []
        for m in mp:
            if isinstance(m, list) and len(m) == 2 and str(m[0]).replace('/', '\\').rstrip('\\').lower() == r'\\mycloudex2ultra\public':
                nm.append([r'\\MYCLOUDEX2ULTRA\Public\FULL HD CINEMA', '/mnt/cinema'])
            else:
                nm.append(m)
        c['map'] = nm
        update_config(mini=c, cinemafix=1)
    except Exception as e:
        print('cinemafix', e)


def mini_conf():
    c = load_config().get('mini') or {}
    return {'on': bool(c.get('on', True)), 'host': str(c.get('host') or 'butchies-ki').strip(), 'user': str(c.get('user') or 'butchies').strip(),
            'port': int(fnum(c.get('port'), 22)) or 22, 'map': [m for m in (c.get('map') or []) if isinstance(m, list) and len(m) == 2],
            'every': c.get('every') if c.get('every') in ('speed', 'second', 'manual') else 'second',
            'dev': str(c.get('dev') or '/dev/dri/renderD128'), 'setup': c.get('setup') or {}}


def mini_key():
    return HOME / 'mini_key'


def ssh_exe():
    e = os.environ.get('BVC_SSH')
    if e:
        return e
    if os.name == 'nt':
        w = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'OpenSSH' / 'ssh.exe'
        if w.is_file():
            return str(w)
    return shutil.which('ssh') or 'ssh'


def ssh_base(c=None):
    c = c or mini_conf()
    b = [ssh_exe(), '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new', '-o', 'ConnectTimeout=6',
         '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=4', '-p', str(c['port'])]
    if mini_key().is_file():
        b += ['-i', str(mini_key())]
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,64}', str(c['user'] or '')) or not re.fullmatch(r'[A-Za-z0-9.:_\[\]-]{1,253}', str(c['host'] or '')) or str(c['host']).startswith('-'):
        raise ValueError('Extern: Name oder Adresse enthält ungültige Zeichen')
    return b + ['%s@%s' % (c['user'], c['host'])]


def mini_run(cmd, timeout=30):
    """Befehl auf dem Mini-PC ausführen -> (Rückgabewert, Text)."""
    c = mini_conf()
    if not c['host'] or not c['user']:
        return 255, 'Adresse oder Benutzer fehlt'
    try:
        r = run(ssh_base(c) + [cmd], timeout=timeout)
        return r.returncode, (r.stdout or b'').decode('utf-8', 'replace') + (r.stderr or b'').decode('utf-8', 'replace')
    except subprocess.TimeoutExpired:
        return 124, 'Zeitüberschreitung'
    except OSError as e:
        return 255, str(e)


def mini_keygen():
    """SSH-Schlüssel für den Mini-PC erzeugen (ohne Passwort). Gibt den öffentlichen Teil zurück."""
    k = mini_key()
    HOME.mkdir(parents=True, exist_ok=True)
    if not k.is_file():
        kg = os.environ.get('BVC_SSHKEYGEN') or (str(Path(ssh_exe()).with_name('ssh-keygen' + ('.exe' if os.name == 'nt' else '')))
                                                  if Path(ssh_exe()).is_absolute() else 'ssh-keygen')
        r = run([kg, '-t', 'ed25519', '-N', '', '-C', 'butchies-converter', '-f', str(k)], timeout=30)
        if r.returncode != 0:
            raise RuntimeError('Schlüssel konnte nicht erzeugt werden: ' + (r.stderr or b'').decode('utf-8', 'replace')[:200])
    return Path(str(k) + '.pub').read_text(encoding='utf-8').strip()


PROBE_SH = r'''
echo "cores=$(nproc 2>/dev/null)"
echo "mem=$(free -g 2>/dev/null | awk '/Mem:/{print $2}')"
echo "ffmpeg=$(command -v ffmpeg)"
echo "vaapi=$(ffmpeg -hide_banner -encoders 2>/dev/null | grep -c _vaapi)"
echo "x265=$(ffmpeg -hide_banner -encoders 2>/dev/null | grep -c libx265)"
echo "render=$(ls /dev/dri/renderD* 2>/dev/null | head -1)"
echo "gpu=$(lspci 2>/dev/null | grep -iE 'vga|display|3d' | head -1 | sed 's/^[^:]*: //')"
echo "os=$(. /etc/os-release 2>/dev/null; echo $PRETTY_NAME)"
echo "host=$(hostname)"
mount 2>/dev/null | grep -E ' type (cifs|nfs)' | sed 's/^/mnt=/'
findmnt -rno TARGET,FSTYPE,SOURCE 2>/dev/null | grep -vE '^/(proc|sys|dev|run|boot|snap)|^/ |tmpfs|overlay' | sed 's/^/fm=/'
for d in /mnt/* /media/* /media/*/* /srv/* /data/* /mnt/*/*; do [ -d "$d" ] && echo "dir=$d"; done 2>/dev/null
'''

STATS_SH = r'''
for h in /sys/class/hwmon/hwmon*; do if [ "$(cat $h/name 2>/dev/null)" = amdgpu ]; then echo "gtemp=$(( $(cat $h/temp1_input 2>/dev/null || echo 0) / 1000 ))"; break; fi; done
echo "gbusy=$(cat /sys/class/drm/card*/device/gpu_busy_percent 2>/dev/null | head -1)"
echo "cpu=$(awk -v n=$(nproc) '{print int($1*100/n)}' /proc/loadavg)"
echo "rx=$(awk 'NR>2 && $1!~/lo:/{s+=$2} END{print s}' /proc/net/dev)"
echo "tx=$(awk 'NR>2 && $1!~/lo:/{s+=$10} END{print s}' /proc/net/dev)"
findmnt -rno TARGET,SOURCE -t cifs,nfs,nfs4 2>/dev/null | while read t s; do
  echo "nas=$t|$s|$(df -B1 --output=size,used,avail "$t" 2>/dev/null | tail -1 | sed 's/^ *//' | tr -s ' ' '|')|$(h=$(echo "$s" | sed -E 's#^//([^/]+)/.*#\1#; s#^([^:]+):.*#\1#'); ping -c1 -W1 "$h" 2>/dev/null | sed -n 's/.*time=\([0-9.]*\).*/\1/p')"
done
'''


def parse_kv(txt):
    d, mnt, fm, dirs, nas = {}, [], [], [], []
    for line in txt.splitlines():
        k, _, v = line.strip().partition('=')
        if k == 'mnt':
            mnt.append(v)
        elif k == 'fm':
            fm.append(v)
        elif k == 'nas':
            nas.append(v)
        elif k == 'dir':
            dirs.append(v)
        elif k:
            d[k] = v.strip()
    d['mounts'] = mnt
    d['fm'], d['dirs'], d['nas'] = fm, dirs, nas
    return d


def mini_map_guess(mounts):
    """Aus „//NAS/Freigabe on /mnt/x type cifs“ -> [Windows-Pfad, Linux-Pfad]."""
    out = []
    for m in mounts:
        r = re.match(r'^//([^/\s]+)/(\S+) on (\S+) type (?:cifs|smb3)', m)
        if r:
            out.append(['\\\\%s\\%s' % (r.group(1), r.group(2).replace('/', '\\')), r.group(3)])
    return out


def mini_probe():
    t0 = time.time()
    rc, txt = mini_run(PROBE_SH, 40)
    if rc != 0 and 'cores=' not in txt:
        MINI.update(ok=False, info={}, err='Keine Verbindung: ' + txt.strip()[-200:], at=time.time())
        return MINI
    d = parse_kv(txt)
    info = {'cores': int(fnum(d.get('cores'))), 'mem': int(fnum(d.get('mem'))), 'ffmpeg': bool(d.get('ffmpeg')),
            'vaapi': int(fnum(d.get('vaapi'))) > 0, 'x265': int(fnum(d.get('x265'))) > 0, 'render': d.get('render') or '',
            'gpu': d.get('gpu') or '', 'os': d.get('os') or '', 'name': d.get('host') or '', 'mounts': d['mounts'], 'ms': int((time.time() - t0) * 1000),
            'mapguess': mini_map_guess(d['mounts']), 'fm': d['fm'][:30], 'dirs': d['dirs'][:80]}
    MINI.update(ok=True, info=info, err='', at=time.time())
    try:
        c = dict(load_config().get('mini') or {})
        if not c.get('map') and info['mapguess']:
            c['map'] = info['mapguess']
            update_config(mini=c)
    except Exception:  # noqa: BLE001
        pass
    return MINI


def mini_stats():
    if not MINI['ok']:
        return {}
    rc, txt = mini_run(STATS_SH, 12)
    d = parse_kv(txt)

    def iv(k):
        return int(fnum(d.get(k))) if d.get(k) not in (None, '') else None
    st = {'gtemp': iv('gtemp'), 'gbusy': iv('gbusy'), 'cpu': iv('cpu')}
    rx, tx, now = int(fnum(d.get('rx'))), int(fnum(d.get('tx'))), time.time()
    old = MINI['stats']
    ok = old.get('_rx') and rx >= old['_rx'] and now > old['_t']
    st['net'] = round((rx - old['_rx']) / (now - old['_t']) / 1e6, 1) if ok else None
    st['up'] = round((tx - old['_tx']) / (now - old['_t']) / 1e6, 1) if ok and old.get('_tx') is not None and tx >= old['_tx'] else None
    st['_rx'], st['_tx'], st['_t'] = rx, tx, now
    nas = []
    for line in d.get('nas', []):
        p = line.split('|')
        if len(p) >= 4:
            def n(i):
                return int(fnum(p[i])) if len(p) > i and p[i] != '' else 0
            nas.append({'target': p[0], 'source': p[1], 'size': n(2), 'used': n(3), 'avail': n(4), 'ping': float(fnum(p[5])) if len(p) > 5 and p[5] != '' else None})
    st['nas'] = nas
    MINI['stats'] = st
    return {k: v for k, v in st.items() if not k.startswith('_')}


NAS = {'ok': False, 'err': '', 'at': 0.0, 'st': {}}
NAS_SH = r"""
a=$(grep '^cpu ' /proc/stat); sleep 1; b=$(grep '^cpu ' /proc/stat)
echo "stat=$a|$b"
echo "load=$(cut -d' ' -f1 /proc/loadavg)"
echo "cores=$(grep -c '^processor' /proc/cpuinfo)"
echo "memt=$(awk '/^MemTotal/{print $2}' /proc/meminfo)"
echo "mema=$(awk '/^MemAvailable/{print $2}' /proc/meminfo)"
echo "memf=$(awk '/^(MemFree|Buffers|Cached)/{s+=$2}END{print s}' /proc/meminfo)"
for z in /sys/class/thermal/thermal_zone*; do [ -r "$z/temp" ] && echo "ctemp=$(cat $z/temp)|$(cat $z/type 2>/dev/null)"; done
for d in /dev/sda /dev/sdb /dev/sdc /dev/sdd; do
  [ -b "$d" ] || continue
  t=$(smartctl -A $d 2>/dev/null | awk '/Temperature_Celsius|Airflow_Temperature/{print $10; exit}')
  [ -n "$t" ] && echo "dtemp=$(basename $d)|$t"
done
"""


def nas_conf():
    c = load_config().get('nas') or {}
    host = str(c.get('host') or '').strip()
    if not host:
        for x in (MINI['stats'].get('nas') or []):
            m = re.match(r'^//([^/]+)/', x.get('source') or '')
            if m:
                host = m.group(1)
                break
    return {'host': host or '192.168.178.25', 'user': str(c.get('user') or 'sshd').strip(), 'port': int(fnum(c.get('port'), 22)) or 22}


def nas_stats():
    """Auslastung und Wärme des NAS per SSH (Schlüssel, nie Passwort)."""
    c = nas_conf()
    try:
        r = run(ssh_base(c) + [NAS_SH], timeout=15)
        txt = (r.stdout or b'').decode('utf-8', 'replace')
        err = (r.stderr or b'').decode('utf-8', 'replace').strip()
        rc = r.returncode
    except subprocess.TimeoutExpired:
        rc, txt, err = 124, '', 'Zeitüberschreitung'
    except OSError as e:
        rc, txt, err = 255, '', str(e)
    d = {}
    for line in txt.splitlines():
        k, _, v = line.strip().partition('=')
        if k:
            d.setdefault(k, []).append(v.strip())
    if rc != 0 and not d.get('stat'):
        NAS.update(ok=False, err=err[:200] or 'Keine Verbindung', at=time.time(), st={})
        return {'ok': False, 'error': NAS['err'], 'host': c['host'], 'user': c['user']}
    st = {'host': c['host']}
    try:
        a, b = (d.get('stat') or [''])[0].split('|')
        fa, fb = [int(x) for x in a.split()[1:9]], [int(x) for x in b.split()[1:9]]
        tot, idle = sum(fb) - sum(fa), (fb[3] + fb[4]) - (fa[3] + fa[4])
        st['cpu'] = max(0, min(100, round(100 * (tot - idle) / tot))) if tot > 0 else None
    except (ValueError, IndexError):
        st['cpu'] = None

    def one(k):
        v = d.get(k)
        return v[0] if v else ''
    st['load'] = fnum(one('load')) if one('load') else None
    st['cores'] = int(fnum(one('cores'))) or None
    mt, ma, mf = int(fnum(one('memt'))), int(fnum(one('mema'))), int(fnum(one('memf')))
    free = ma or mf
    st['ram'] = round(100 * (mt - free) / mt) if mt > 0 else None
    st['ramt'] = mt * 1024
    ts = []
    zs = []
    for x in d.get('ctemp', []):
        t, _, nm = x.partition('|')
        v = fnum(t)
        v = v / 1000 if v > 200 else v
        if 0 < v < 120:
            ts.append(round(v))
            zs.append('%s: %d °C' % (nm or 'Messpunkt', round(v)))
    st['ctemp'] = max(ts) if ts else None
    st['zones'] = zs
    ds = []
    for x in d.get('dtemp', []):
        p = x.split('|')
        if len(p) == 2 and 0 < fnum(p[1]) < 120:
            ds.append({'dev': p[0], 'temp': int(fnum(p[1]))})
    st['disks'] = ds
    NAS.update(ok=True, err='', at=time.time(), st=st)
    return {'ok': True, 'st': st}


def nas_setup_cmd():
    c = nas_conf()
    pub = str(mini_key()) + '.pub'
    return ('type "%s" | ssh %s@%s "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys"'
            % (pub, c['user'], c['host'])), c


NAS_REMOTE_SH = r"""
H="$HOME"; KEY='__KEY__'
mkdir -p "$H/.ssh"; chmod 700 "$H/.ssh"
grep -qF "$KEY" "$H/.ssh/authorized_keys" 2>/dev/null || echo "$KEY" >> "$H/.ssh/authorized_keys"
chmod 600 "$H/.ssh/authorized_keys"
echo "OK: Schluessel am NAS eingetragen"
P=""
for d in /mnt/HD/HD_a2 /mnt/HD/HD_b2 /mnt/HD/HD_c2 /mnt/HD/HD_d2; do if [ -d "$d" ]; then P="$d"; break; fi; done
if [ -z "$P" ]; then echo "INFO: kein Datenlaufwerk gefunden - nach einem NAS-Neustart diese Einrichtung wiederholen"; exit 0; fi
D="$P/butchies-ssh"; mkdir -p "$D"
echo "$KEY" > "$D/key.pub"
printf '%s\n' '#!/bin/sh' "mkdir -p \"$H/.ssh\"; chmod 700 \"$H/.ssh\"" "grep -qF \"\$(cat $D/key.pub)\" \"$H/.ssh/authorized_keys\" 2>/dev/null || cat $D/key.pub >> \"$H/.ssh/authorized_keys\"" "chmod 600 \"$H/.ssh/authorized_keys\"" > "$D/restore.sh"
chmod +x "$D/restore.sh"
S="$P/Nas_Prog/docker/start.sh"
if [ -f "$S" ]; then
  grep -qF "butchies-ssh/restore.sh" "$S" || { cp "$S" "$S.bak-ssh"; echo "sh $D/restore.sh" >> "$S"; }
  echo "OK: dauerhaft eingerichtet (bleibt auch nach NAS-Neustart)"
else
  echo "INFO: Start-Datei $S fehlt - nach einem NAS-Neustart diese Einrichtung wiederholen"
fi
"""


def nas_setup_ps1():
    """PowerShell-Datei, die den Schluessel am NAS dauerhaft einrichtet (kein Passwort in der Datei)."""
    mini_keygen()
    c = nas_conf()
    if not re.fullmatch(r'[A-Za-z0-9._-]{1,64}', c['user']) or not re.fullmatch(r'[A-Za-z0-9.:_-]{1,253}', c['host']):
        raise ValueError('NAS: Name oder Adresse enthaelt ungueltige Zeichen')
    pub = Path(str(mini_key()) + '.pub')
    k = pub.read_text(encoding='utf-8').strip()
    if not re.fullmatch(r"[A-Za-z0-9+/=@._ -]{20,2000}", k):
        raise ValueError('Schluessel hat ein unerwartetes Format')
    sh = NAS_REMOTE_SH.replace('__KEY__', k).replace('\r', '')
    ps = ("$ErrorActionPreference='Continue'\r\n"
          "Write-Host 'Butchies Video Converter AI - NAS einrichten' -ForegroundColor Cyan\r\n"
          "Write-Host 'Benutzer: %(u)s   NAS: %(h)s' -ForegroundColor Yellow\r\n"
          "Write-Host 'Gleich fragt Windows nach dem NAS-Passwort (SSH-Passwort). Es wird beim Tippen nicht angezeigt - tippen und Enter.' -ForegroundColor Yellow\r\n"
          "$s = @'\r\n%(sh)s\r\n'@\r\n"
          "$s = $s -replace \"`r\",''\r\n"
          "$s | ssh -o StrictHostKeyChecking=accept-new -p %(p)d %(u)s@%(h)s 'sh -s'\r\n"
          "Write-Host ''\r\n"
          "Write-Host 'Pruefe ohne Passwort ...' -ForegroundColor Cyan\r\n"
          "$r = ssh -i '%(key)s' -o BatchMode=yes -o StrictHostKeyChecking=accept-new -p %(p)d %(u)s@%(h)s 'echo FERTIG' 2>&1\r\n"
          "if ($r -match 'FERTIG') { Write-Host 'FERTIG - das Programm zeigt die NAS-Werte in spaetestens 30 Sekunden. Fenster kann zu.' -ForegroundColor Green } else { Write-Host ('Klappt noch nicht: ' + $r) -ForegroundColor Red; Write-Host 'Passwort falsch? SSH am NAS an? Nochmal versuchen.' -ForegroundColor Red }\r\n"
          % {'u': c['user'], 'h': c['host'], 'p': c['port'], 'sh': sh.replace('\n', '\r\n'), 'key': str(mini_key())})
    out = HOME / 'nas-einrichten.ps1'
    out.write_text('\ufeff' + ps, encoding='utf-8')
    return out, c


def nas_setup_open():
    out, c = nas_setup_ps1()
    if os.name != 'nt':
        return {'ok': False, 'error': 'Nur unter Windows', 'file': str(out)}
    subprocess.Popen(['cmd.exe', '/c', 'start', 'BMC NAS einrichten', 'powershell.exe', '-NoExit', '-ExecutionPolicy', 'Bypass', '-File', str(out)])
    return {'ok': True, 'file': str(out), 'user': c['user'], 'host': c['host']}


_IPC = {}


def host_ip(h):
    h = str(h).strip().lower()
    if h not in _IPC:
        try:
            import socket
            _IPC[h] = socket.gethostbyname(h)
        except Exception:  # noqa: BLE001
            _IPC[h] = h
    return _IPC[h]



def mini_mounts_check():
    """Prüft auf dem Extern, ob die zugeordneten Ordner (z. B. /mnt/public) da und gefüllt sind."""
    out = []
    for win, lin in mini_conf()['map']:
        lin = str(lin).rstrip('/') or '/'
        q = shlex_q(lin)
        # erst hineinschauen (weckt x-systemd.automount), bis zu 3x mit Pause
        txt = ''
        for _ in range(3):
            rc, txt = mini_run('ls -A %s >/dev/null 2>&1; if [ -n "$(ls -A %s 2>/dev/null | head -1)" ]; then echo OK; else echo MISSING; fi' % (q, q), 25)
            if 'OK' in (txt or ''):
                break
            time.sleep(3)
        # Extern nicht erreichbar (z. B. Neustart) = kein Einhänge-Fehler
        ok = 'MISSING' not in (txt or '')
        m = re.match(r'^\\\\([^\\]+)\\([^\\]+)(.*)$', str(win).replace('/', '\\'))
        out.append({'win': win, 'lin': lin, 'ok': ok, 'server': m.group(1) if m else '', 'share': m.group(2) if m else '',
                    'sub': m.group(3).strip('\\').replace('\\', '/') if m else '',
                    'ip': host_ip(m.group(1)) if m else ''})
    return out


def mini_autosetup(sudo_pw, nas_user, nas_pw, va=True):
    """2.14.9: richtet den Extern selbst ein (NAS fest einbinden + Grafik-Treiber).
    Passwörter werden NUR für diesen einen Aufruf benutzt, nie gespeichert oder protokolliert
    (das NAS-Passwort landet nur in /root/.nas-zugang auf dem Extern, chmod 600)."""
    import base64
    c = mini_conf()
    u = c['user'] or 'butchies'
    b64 = lambda t: base64.b64encode(t.encode('utf-8')).decode()
    L = ['set -u', 'export DEBIAN_FRONTEND=noninteractive', 'echo "@@ Pakete werden installiert …"',
         'apt-get update -qq >/dev/null 2>&1 || true',
         'apt-get install -y -qq cifs-utils %s >/dev/null 2>&1 && echo "OK Pakete" || echo "FEHLER Pakete"' % ('mesa-va-drivers vainfo' if va else ''),
         'usermod -aG render,video %s && echo "OK Grafik-Freigabe"' % shlex_q(u)]
    if nas_user:
        L.append('echo %s | base64 -d > /root/.nas-zugang && chmod 600 /root/.nas-zugang && echo "OK NAS-Zugang"'
                 % shlex_q(b64('username=%s\npassword=%s\n' % (nas_user, nas_pw or ''))))
    # alle früher von uns eingetragenen NAS-Zeilen entfernen (z. B. altes /mnt/public)
    L += ["for p in $(awk '/credentials=\\/root\\/\\.nas-zugang/ {print $2}' /etc/fstab); do umount -l \"$(printf '%b' \"$p\")\" 2>/dev/null; done; true",
          "sed -i '\\#credentials=/root/.nas-zugang#d' /etc/fstab"]
    for m in c['map']:
        win, lin = str(m[0]), str(m[1]).rstrip('/') or '/'
        mm = re.match(r'^\\\\([^\\]+)\\([^\\]+)(.*)$', win.replace('/', '\\'))
        if not mm:
            continue
        ip = host_ip(mm.group(1)) or mm.group(1)
        sub = mm.group(3).strip('\\').replace('\\', '/')
        remote = ('//%s/%s%s' % (ip, mm.group(2), '/' + sub if sub else '')).replace(' ', '\\040')
        lp = lin.replace(' ', '\\040')
        line = '%s %s cifs credentials=/root/.nas-zugang,uid=%s,gid=%s,iocharset=utf8,vers=3.0,nofail,_netdev,x-systemd.automount 0 0' % (remote, lp, u, u)
        L += ['mkdir -p %s' % shlex_q(lin),
              "sed -i %s /etc/fstab" % shlex_q('\\#%s cifs#d' % lp.replace('\\', '\\\\')),
              'echo %s | base64 -d >> /etc/fstab' % shlex_q(b64(line + '\n')),
              'umount -l %s 2>/dev/null; true' % shlex_q(lin)]
    L += ['systemctl daemon-reload', 'mount -a 2>&1 | grep -v "^$" | sed "s/^/INFO /"']
    for m in c['map']:
        lin = str(m[1]).rstrip('/') or '/'
        L.append('if [ -n "$(ls -A %s 2>/dev/null | head -1)" ]; then echo "OK NAS %s"; else echo "FEHLER NAS %s nicht erreichbar (Benutzer/Passwort vom NAS prüfen)"; fi' % (shlex_q(lin), lin, lin))
    if va:
        L.append('if vainfo 2>/dev/null | grep -q "HEVCMain.*EncSlice"; then echo "OK Grafik HEVC"; else echo "INFO Grafik: vainfo zeigt kein HEVC-Umwandeln"; fi')
    script = '\n'.join(L) + '\n'
    try:
        r = subprocess.run(ssh_base(c) + ["sudo -S -p '' bash -s"], input=((sudo_pw or '') + '\n' + script).encode('utf-8'),
                           capture_output=True, timeout=900, **({'creationflags': 0x08000000} if os.name == 'nt' else {}))
        out = (r.stdout or b'').decode('utf-8', 'replace') + (r.stderr or b'').decode('utf-8', 'replace')
    except subprocess.TimeoutExpired:
        return {'ok': False, 'lines': ['FEHLER Zeitüberschreitung']}
    except OSError as e:
        return {'ok': False, 'lines': ['FEHLER ' + str(e)]}
    lines = [x.strip() for x in out.splitlines() if x.strip() and not x.startswith('@@')]
    if any('incorrect password' in x.lower() or 'falsches passwort' in x.lower() or 'sorry, try again' in x.lower() for x in lines):
        return {'ok': False, 'lines': ['FEHLER Passwort vom Extern ist falsch.']}
    ok = not any(x.startswith('FEHLER') for x in lines) and any(x.startswith('OK') for x in lines)
    return {'ok': ok, 'lines': [x for x in lines if x.startswith(('OK', 'FEHLER', 'INFO'))][:30]}


def shlex_q(x):
    import shlex
    return shlex.quote(x)

def mini_path(p):
    """Windows-/UNC-Pfad -> Pfad auf dem Mini-PC (laut Zuordnung)."""
    p = str(p)
    norm = p.replace('/', '\\')
    low = norm.lower()
    for win, lin in mini_conf()['map']:
        w = str(win).replace('/', '\\').rstrip('\\').lower()
        if low == w or low.startswith(w + '\\'):
            return str(lin).rstrip('/') + '/' + norm[len(w):].lstrip('\\').replace('\\', '/')
        # Zuordnung mit IP-Adresse (\\192.168.x.x\Freigabe) passt auch auf den Namen (\\NAS\Freigabe)
        m1, m2 = re.match(r'^\\\\([^\\]+)\\([^\\]+)', low), re.match(r'^\\\\([^\\]+)\\([^\\]+)', w)
        if m1 and m2 and m1.group(2) == m2.group(2) and host_ip(m1.group(1)) == host_ip(m2.group(1)):
            rest = norm[len(m1.group(0)):].lstrip('\\').replace('\\', '/')
            return str(lin).rstrip('/') + ('/' + rest if rest else '')
    raise RuntimeError('Der Pfad „%s“ ist auf dem Mini-PC nicht eingebunden (Einstellung „Mini-PC“ → Ordner-Zuordnung).' % p)


def mini_cmd(j, args, tmp):
    """ssh-Befehl: ffmpeg auf dem Mini-PC mit Fortschritt auf stdout. Prozessnummer in /tmp/bvc-<id>.pid (für Stopp/Pause)."""
    import shlex
    c = mini_conf()
    rsrc, rtmp = mini_path(j['src']), mini_path(tmp)
    MARK = '@@BVCIN@@'
    if j.get('cached') and not j.get('ram'):
        # Stapel-Modus: Ergebnis erst auf die SSD vom Extern, zurück aufs NAS erst wenn der ganze Stapel fertig ist
        j['lout'] = '$HOME/bvc-out/%s%s' % (j['id'], Path(str(tmp)).suffix.lower() or '.mkv')
        rtmp = '@@BVCOUT@@'
    a = [x.replace('{NULL}', '/dev/null') for x in fill_args(args, MARK if j.get('cached') else rsrc, rtmp, None)]
    ff = ['ffmpeg', '-hide_banner', '-nostdin', '-y', '-progress', 'pipe:1', '-nostats'] + a
    j['rpid'] = '/tmp/bvc-%s.pid' % j['id']
    q = ' '.join(shlex.quote(x) for x in ff)
    pre = ''
    if j.get('cached'):
        # von der SSD lesen, falls die Kopie (noch) da ist – sonst wie bisher direkt vom NAS
        cp = mini_cache_path(j)
        q = q.replace(MARK, '"$IN"')
        if j.get('ram'):
            # 3.0.65 Arbeitsspeicher-Puffer: nur der Eingang kommt aus dem RAM, das Ergebnis geht wie gewohnt direkt aufs NAS
            pre = 'IN="%s"; [ -f "$IN" ] || IN=%s; ' % (cp, shlex.quote(rsrc))
        else:
            q = q.replace("'@@BVCOUT@@'", '"$OUT"').replace('@@BVCOUT@@', '"$OUT"')
            pre = 'mkdir -p "$HOME/bvc-out"; OUT="%s"; IN="%s"; [ -f "$IN" ] || IN=%s; ' % (j['lout'], cp, shlex.quote(rsrc))
    return ssh_base(c) + [pre + 'echo $$ > %s; exec %s' % (j['rpid'], q)]


MINI_CACHE_N = 10        # so viele wartende Extern-Filme vorab auf die SSD vom Extern holen
MINI_CACHE_FREE_GB = 25  # immer so viel Platz auf der SSD frei lassen


def mini_cache_path(j):
    import hashlib
    return ('/dev/shm/bvc-cache/%s%s' if j.get('ram') else '$HOME/bvc-cache/%s%s') % (hashlib.sha1(str(j['src']).encode('utf-8')).hexdigest()[:16], Path(str(j['src'])).suffix.lower() or '.mkv')


BATCH = {'phase': ''}   # '' | 'holen' | 'zurück'  (+ i, n, name, done, total, mbs für das Fortschrittsfenster)


def mini_copy_watch(cmd, remote_part, total, timeout=3600):
    """Kopier-Befehl auf dem Extern ausführen und dabei alle 2 s die Größe der Zieldatei messen (für den Balken)."""
    res = {}
    th = threading.Thread(target=lambda: res.update(r=mini_run(cmd, timeout)), daemon=True)
    th.start()
    last, lt = 0, time.time()
    while th.is_alive():
        th.join(2)
        rc, txt = mini_run('stat -c %%s %s 2>/dev/null || echo 0' % remote_part, 10)
        try:
            cur = int((txt or '0').strip().splitlines()[-1])
        except ValueError:
            continue
        now = time.time()
        if cur >= last and now > lt:
            BATCH['mbs'] = round((cur - last) / 1048576 / (now - lt), 1)
        last, lt = cur, now
        BATCH['done'] = min(cur, total or cur)
    return res.get('r', (255, ''))


MINI_FIRST = {'done': False}


def intern_hold():
    """Beim ersten Start wartet Intern, bis der Extern seinen ersten Stapel aufs SSD geholt hat (NAS ganz für ihn)."""
    if MINI_FIRST['done'] or not MINI.get('ok') or not mini_opt('mini_hold') or not mini_opt('mini_batch'):
        return False
    return any(x.get('slot') == 'mini' and x.get('state') == 'wartet' and not x.get('cancel') and x.get('cachefail', 0) < 2
               for x in list(JOBS.values()))


def mini_opt(k):
    """Schalter zum Ausprobieren (Standard an): mini_batch = Stapel über die SSD, mini_hold = Intern wartet beim 1. Stapel."""
    return bool(load_config().get(k, False))   # 2.16.3: Experimentell – Standard AUS


def mini_bw():
    """Kopier-Bremse fürs Holen/Zurückkopieren in Mbit/s (0 = ohne Bremse). Standard 100 (Nutzerwunsch)."""
    try:
        return max(0, int(load_config().get('mini_bw', 100)))
    except (TypeError, ValueError):
        return 100


def mini_cp(src, dst):
    """Shell-Befehl: kopieren mit Bremse (rsync --bwlimit in KB/s), ohne rsync normales cp."""
    bw = mini_bw()
    if not bw:
        return 'cp %s %s' % (src, dst)
    return ('if command -v rsync >/dev/null 2>&1; then rsync --inplace --bwlimit=%d %s %s; else cp %s %s; fi'
            % (bw * 125, src, dst, src, dst))


MINI_RAM_RESERVE_MB = 10240   # so viel Arbeitsspeicher bleibt auf dem Extern immer frei


def mini_ram_on():
    """3.0.65 (Nutzerwunsch): Filme vor dem Umwandeln in den Arbeitsspeicher (/dev/shm, Standard = halber RAM) vom Extern holen
    und schon umwandeln, während die nächsten nachgeholt werden. Schalter in der Extern-Kopfzeile (config mini_ram), Standard AUS."""
    return bool(load_config().get('mini_ram', False)) and not mini_opt('mini_batch')


def mini_ram_step(jobs):
    """Holt den nächsten wartenden Film in den Arbeitsspeicher (parallel zum laufenden Umwandeln)."""
    import shlex
    waiting = [j for j in jobs if j.get('state') == 'wartet' and not j.get('cached') and j.get('cachefail', 0) < 2]
    if not waiting or sum(1 for j in jobs if j.get('cached') and j.get('state') in ('wartet', 'läuft')) >= MINI_CACHE_N:
        return
    j = waiting[0]
    try:
        rsrc = mini_path(j['src'])
    except Exception:  # noqa: BLE001
        j['cachefail'] = 9
        return
    j['ram'] = True
    cp = mini_cache_path(j)
    need = int((j.get('ssize') or 0) / 1048576) + 512
    sh = ('mkdir -p /dev/shm/bvc-cache; f="%s"; [ -f "$f" ] && echo CACHED && exit 0; '
          'av=$(df -BM --output=avail /dev/shm | tail -1 | tr -dc 0-9); [ "${av:-0}" -lt %d ] && echo NOSPACE && exit 0; '
          'mem=$(awk \'/MemAvailable/{print int($2/1024)}\' /proc/meminfo); [ "${mem:-0}" -lt %d ] && echo NOSPACE && exit 0; '
          '%s && mv "$f.part" "$f" && echo CACHED || { rm -f "$f.part"; echo FAIL; }'
          % (cp, need, need + MINI_RAM_RESERVE_MB, mini_cp(shlex.quote(rsrc), '"$f.part"')))
    j['phase'] = 'wird in den Arbeitsspeicher geholt …'
    rc, txt = mini_copy_watch(sh, '"%s.part"' % cp, j.get('ssize') or 0)
    j['phase'] = ''
    if 'CACHED' in (txt or ''):
        if j.get('state') == 'wartet' and not j.get('cancel'):
            j['cached'] = True
            QEVENT.set()
        else:
            mini_run('rm -f "%s"' % cp, 15)
    elif 'NOSPACE' in (txt or ''):
        if not any(x.get('cached') for x in jobs):
            j['cachefail'] = 9          # passt gar nicht in den Arbeitsspeicher: direkt vom NAS
    else:
        j['cachefail'] = j.get('cachefail', 0) + 1


def mini_may_start(j):
    """Extern startet nur Filme, die schon auf seiner SSD liegen (oder nicht kopiert werden können),
    und nie während er gerade holt oder zurückkopiert."""
    if not mini_opt('mini_batch'):
        if mini_ram_on() and MINI.get('ok'):          # Arbeitsspeicher-Puffer: erst starten, wenn der Film im RAM liegt
            return bool(j.get('cached') or j.get('cachefail', 0) >= 2)
        return True
    if BATCH['phase']:
        return False
    return bool(j.get('cached') or j.get('cachefail', 0) >= 2)


def mini_push(j):
    """Ein fertiges Ergebnis von der Extern-SSD aufs NAS bringen und wie gewohnt abschließen."""
    import shlex
    tmp, final = Path(j['tmp']), Path(j['final'])
    rtmp = mini_path(tmp)
    lo = j['lout'].replace('$HOME', '"$HOME"')
    r0, t0 = mini_run('stat -c %%s %s 2>/dev/null || echo 0' % lo, 10)
    try:
        BATCH['total'] = int((t0 or '0').strip().splitlines()[-1])
    except ValueError:
        BATCH['total'] = 0
    rc, txt = mini_copy_watch('%s && rm -f %s && echo PUSHOK' % (mini_cp(lo, shlex.quote(rtmp)), lo), shlex.quote(rtmp), BATCH['total'])
    if 'PUSHOK' not in (txt or ''):
        j['pushfail'] = j.get('pushfail', 0) + 1
        if j['pushfail'] >= 3:
            j.update(state='fehler', error='Zurückkopieren aufs NAS fehlgeschlagen (Datei liegt noch auf dem Extern in ~/bvc-out):\n' + (txt or '')[-400:])
        return
    mini_run('rm -f "%s"' % mini_cache_path(j), 20)
    for _ in range(10):
        if tmp.exists():
            break
        time.sleep(2)
    try:
        tmp.replace(final)
        j['out'], j['state'], j['size'], j['phase'] = str(final), 'fertig', final.stat().st_size, ''
        shutil.rmtree(j.get('work') or '', ignore_errors=True)
        if j.get('kind') != 'compat':
            stats_add(j)
        own_add(final, j.get('src'))
        act_converted(j, final)
    except OSError as e:
        j.update(state='fehler', error='Ergebnis liegt auf dem NAS als .teil-Datei, Umbenennen ging nicht: %s' % e)


def mini_prefetch_loop():
    """2.15.1 (Nutzerwunsch Stapel): 1) bis zu 10 wartende Filme nacheinander auf die SSD vom Extern holen,
    2) alle umwandeln (Ergebnis auf der SSD), 3) wenn keiner mehr wartet/läuft: alle Ergebnisse aufs NAS,
    Kopien löschen, 4) nächster Stapel. Das NAS wird so nie gleichzeitig mit dem Umwandeln belastet."""
    import shlex
    last_clean = 0
    while True:
        time.sleep(5)
        try:
            if not MINI.get('ok'):
                continue
            jobs = [j for j in list(JOBS.values()) if j.get('slot') == 'mini' and not j.get('cancel')]
            if mini_ram_on() and not any(j.get('state') == 'fertig-lokal' for j in jobs):
                if time.time() - last_clean > 3600:
                    last_clean = time.time()
                    mini_run('mkdir -p /dev/shm/bvc-cache; find /dev/shm/bvc-cache -type f -mmin +2880 -delete 2>/dev/null; rm -f /dev/shm/bvc-cache/*.part', 30)
                mini_ram_step(jobs)
                continue
            if not mini_opt('mini_batch') and not any(j.get('state') == 'fertig-lokal' for j in jobs):
                continue
            running = any(j.get('state') == 'läuft' for j in jobs)
            ready = [j for j in jobs if j.get('state') == 'wartet' and (j.get('cached') or j.get('cachefail', 0) >= 2)]
            local = [j for j in jobs if j.get('state') == 'fertig-lokal']
            if not any(j.get('state') in ('wartet', 'läuft', 'fertig-lokal') for j in jobs):
                MINI_FIRST['done'] = False
            if running or ready:
                continue
            if local:                                   # Stapel fertig -> zurück aufs NAS
                BATCH['phase'] = 'zurück'
                try:
                    for k_, j in enumerate(local):
                        j['phase'] = 'wird aufs NAS kopiert …'
                        BATCH.update(i=k_ + 1, n=len(local), name=j.get('name', ''), done=0, total=0, mbs=0)
                        mini_push(j)
                finally:
                    BATCH.clear()
                    BATCH['phase'] = ''
                continue
            waiting = [j for j in jobs if j.get('state') == 'wartet' and not j.get('cached') and j.get('cachefail', 0) < 2][:MINI_CACHE_N]
            if not waiting:
                continue
            if time.time() - last_clean > 3600:
                last_clean = time.time()
                mini_run('mkdir -p "$HOME/bvc-cache" "$HOME/bvc-out"; find "$HOME/bvc-cache" -type f -mmin +2880 -delete 2>/dev/null; rm -f "$HOME"/bvc-cache/*.part', 30)
            BATCH['phase'] = 'holen'
            try:
                for j in waiting:                       # neuer Stapel: einer nach dem anderen holen
                    if j.get('state') != 'wartet' or j.get('cancel'):
                        continue
                    try:
                        rsrc = mini_path(j['src'])
                    except Exception:
                        j['cachefail'] = 9
                        continue
                    cp = mini_cache_path(j)
                    need = int((j.get('ssize') or 0) / 1e9) * 2 + MINI_CACHE_FREE_GB
                    sh = ('mkdir -p "$HOME/bvc-cache"; f="%s"; [ -f "$f" ] && echo CACHED && exit 0; '
                          'free=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc 0-9); [ "${free:-0}" -lt %d ] && echo NOSPACE && exit 0; '
                          '%s && mv "$f.part" "$f" && echo CACHED || { rm -f "$f.part"; echo FAIL; }'
                          % (cp, need, mini_cp(shlex.quote(rsrc), '"$f.part"')))
                    j['phase'] = 'wird auf die Extern-SSD geholt …'
                    BATCH.update(i=waiting.index(j) + 1, n=len(waiting), name=j.get('name', ''), done=0, total=j.get('ssize') or 0, mbs=0)
                    rc, txt = mini_copy_watch(sh, '"%s.part"' % cp, j.get('ssize') or 0)
                    j['phase'] = ''
                    if 'CACHED' in (txt or ''):
                        if j.get('state') == 'wartet' and not j.get('cancel'):
                            j['cached'] = True
                        else:
                            mini_run('rm -f "%s"' % cp, 15)
                    elif 'NOSPACE' in (txt or ''):
                        if not any(x.get('cached') for x in jobs):
                            j['cachefail'] = 9          # gar kein Platz: direkt vom NAS
                        break
                    else:
                        j['cachefail'] = j.get('cachefail', 0) + 1
            finally:
                BATCH.clear()
                BATCH['phase'] = ''
                MINI_FIRST['done'] = True
                QEVENT.set()
        except Exception as e:  # noqa: BLE001
            BATCH['phase'] = ''
            print('prefetch', e)


def mini_signal(j, sig):
    if j.get('rpid'):
        mini_run('kill -%s $(cat %s) 2>/dev/null' % (sig, j['rpid']), 10)



def cancel_job(jid):
    j = JOBS.get(jid)
    if not j:
        return
    j['cancel'] = True
    was = j['state']
    if was in ('wartet', 'wartet-netz', 'wartet-neu'):
        j['state'], j['hold'] = 'abgebrochen', ''
    p = j.get('proc')
    if p and p.poll() is None:
        try:
            if j.get('paused') or was == 'wartet-netz':
                suspend(p, False)
            if j.get('slot') == 'mini':
                mini_signal(j, 'TERM')
            p.kill()
        except Exception:  # noqa: BLE001
            pass
    if was == 'läuft':
        # 3.0.85: Stopp wirkt SOFORT in der Anzeige; endet der Arbeiter nicht (hängende NAS-Verbindung), bekommt der Slot nach 10 s einen neuen Arbeiter
        j['state'] = 'abgebrochen'

        def check(jj=j):
            if not jj.get('wend'):
                jj['tok'] = jj.get('tok', 0) + 1
                replace_worker(jj.get('slot', 'cpu'))
        threading.Timer(10, check).start()


def stall_loop():
    """3.0.85: Hängt FFmpeg länger als STALL_S ohne Fortschritt (typisch nach Netz-/NAS-Ausfall), wird es beendet und der Film neu gestartet."""
    while True:
        time.sleep(STALL_POLL)
        try:
            for j in list(JOBS.values()):
                p = j.get('proc')
                if j.get('state') != 'läuft' or not p or p.poll() is not None or j.get('paused') or j.get('hold') or j.get('cancel'):
                    continue
                if time.time() - j.get('lastp', time.time()) < STALL_S:
                    continue
                if not j.get('stall'):
                    j['stall'] = True
                    j['stallat'] = time.time()
                    log_line('%s: seit %d s kein Fortschritt – FFmpeg wird beendet' % (j.get('name'), STALL_S))
                    try:
                        if j.get('slot') == 'mini':
                            mini_signal(j, 'TERM')
                        p.kill()
                    except Exception:  # noqa: BLE001
                        pass
                elif time.time() - j.get('stallat', 0) > 45 and not j.get('stuck'):
                    # FFmpeg lässt sich nicht beenden (hängt im Netzwerk-Zugriff): Lauf ablösen, Film neu einreihen, Arbeiter ersetzen
                    j['stuck'] = True
                    j['tok'] = j.get('tok', 0) + 1
                    j.update(state='wartet-netz', hold='Verbindung hing – startet neu, sobald alles wieder da ist', proc=None, stall=False)
                    replace_worker(j.get('slot', 'cpu'))
                    j['netn'] = j.get('netn', 0)
                    net_wait_restart(j)
        except Exception:  # noqa: BLE001
            pass


def busy():
    return any(j['state'] in ('läuft', 'wartet', 'wartet-netz') for j in JOBS.values())


AWAKE = {'state': None, 'off_at': 0, 'info': 'aus'}


def idle_seconds():
    """Sekunden seit der letzten Maus-/Tastatureingabe (nur Windows)."""
    if os.name != 'nt':
        return 0
    import ctypes

    class LII(ctypes.Structure):
        _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]
    li = LII()
    li.cbSize = ctypes.sizeof(LII)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000.0


def display_wanted():
    """Will ein anderes Programm den Bildschirm an haben? (YouTube im Browser, VLC, Netflix, Präsentation …)
    Video-Player melden das bei Windows an (ES_DISPLAY_REQUIRED bzw. Power-Request „Anzeige“). Dazu: Vollbild-Programm.
    Dann werden die Monitore NICHT ausgeschaltet."""
    if os.name != 'nt':
        return False
    try:
        import ctypes
        st = ctypes.c_ulong(0)
        # CallNtPowerInformation(SystemExecutionState = 16): Summe aller Anforderungen aller Programme
        if ctypes.windll.powrprof.CallNtPowerInformation(16, None, 0, ctypes.byref(st), ctypes.sizeof(st)) == 0 and st.value & 0x2:
            return True
    except Exception:  # noqa: BLE001
        pass
    try:
        return fullscreen_app() or media_playing()
    except Exception:  # noqa: BLE001
        return False


def media_playing():
    """Läuft gerade Ton/Video in einem anderen Programm? (Windows-Medienwiedergabe, z. B. YouTube im Browser)
    Ergebnis 2 Minuten zwischenspeichern – PowerShell zu starten kostet Rechenzeit."""
    if time.time() - MEDIA_CACHE['t'] < 120:
        return MEDIA_CACHE['v']
    MEDIA_CACHE['t'] = time.time()
    MEDIA_CACHE['v'] = False
    try:
        r = run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
                 '[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]|Out-Null;'
                 '$m=[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync();'
                 'while($m.Status -eq 0){Start-Sleep -m 50};'
                 '$x=$m.GetResults().GetSessions()|?{$_.GetPlaybackInfo().PlaybackStatus -eq 4};if($x){1}else{0}'], timeout=15)
        MEDIA_CACHE['v'] = r.stdout.strip().endswith(b'1')
        return MEDIA_CACHE['v']
    except Exception:  # noqa: BLE001
        return False


AOAC = [False]
PREQ = {'h': None}


def modern_standby():
    """Moderner Standby (S0, viele Mini-PCs/Laptops): Bildschirm aus = PC geht in Standby. Dort schalten wir Monitore NICHT aus."""
    if os.name != 'nt':
        return False
    try:
        import ctypes
        buf = (ctypes.c_ubyte * 76)()
        if ctypes.windll.powrprof.GetPwrCapabilities(ctypes.byref(buf)):
            return bool(buf[19])                         # SYSTEM_POWER_CAPABILITIES.AoAc
    except Exception:  # noqa: BLE001
        pass
    return False


def power_request(on):
    """Zusätzlich zu SetThreadExecutionState: echte Power-Requests (System + Ausführung) – die beachtet Windows auch
    beim modernen Standby. Sieht man mit „powercfg /requests“."""
    if os.name != 'nt':
        return
    try:
        import ctypes
        k = ctypes.windll.kernel32
        k.PowerCreateRequest.restype = ctypes.c_void_p
        if on and not PREQ['h']:
            class RC(ctypes.Structure):
                _fields_ = [('Version', ctypes.c_ulong), ('Flags', ctypes.c_ulong), ('Reason', ctypes.c_wchar_p)]
            rc = RC(0, 1, 'Butchies Video Converter AI wandelt Videos um')      # POWER_REQUEST_CONTEXT_SIMPLE_STRING
            h = k.PowerCreateRequest(ctypes.byref(rc))
            if h and h != ctypes.c_void_p(-1).value:
                for t in (1, 3):                                                 # SystemRequired, ExecutionRequired
                    k.PowerSetRequest(ctypes.c_void_p(h), t)
                PREQ['h'] = h
        elif not on and PREQ['h']:
            for t in (1, 3):
                k.PowerClearRequest(ctypes.c_void_p(PREQ['h']), t)
            k.CloseHandle(ctypes.c_void_p(PREQ['h']))
            PREQ['h'] = None
    except Exception:  # noqa: BLE001
        pass


MEDIA_CACHE = {'t': 0, 'v': False}


def awake_loop():
    AOAC[0] = modern_standby()
    """Solange umgewandelt wird: kein Ruhezustand. Monitore nach X Minuten ohne Eingabe aus
    (Einstellung 'monoff' in Minuten, 0 = nie). Die Aktion 'Danach' kommt erst am Ende der Liste (UI)."""
    while True:
        try:
            b = busy()
            if os.name == 'nt':
                import ctypes
                want = 0x80000041 if b else 0x80000000      # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_AWAYMODE_REQUIRED
                if want != AWAKE['state']:
                    if not ctypes.windll.kernel32.SetThreadExecutionState(want) and b:
                        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
                    AWAKE['state'] = want
                    power_request(b)
                mins = load_config().get('monoff', 5)
                idle = idle_seconds()
                if b and mins and idle >= mins * 60 and AWAKE['off_at'] < time.time() - idle and not AOAC[0] and not display_wanted():
                    # SC_MONITORPOWER = 2 -> Monitore aus (gehen bei Mausbewegung wieder an)
                    ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
                    AWAKE['off_at'] = time.time()
            AWAKE['info'] = 'an' if b else 'aus'
        except Exception:  # noqa: BLE001
            pass
        time.sleep(15)


def stop_all():
    for jid in list(JOBS):
        cancel_job(jid)
    for p in list(STREAMS.values()):
        try:
            p.kill()
        except Exception:  # noqa: BLE001
            pass


# ---------- Standbilder, Proben, VMAF ----------
def frame_vf(e, w, tonemap=True):
    vf = []
    if e.get('hdr') and tonemap and FILTERS['zscale']:
        vf.append(TONEMAP)
    vf.append('scale=%d:-2:flags=bicubic' % w)
    return ','.join(vf)


def grab(path, t, out, vf, timeout=60):
    r = run([FFMPEG, '-hide_banner', '-v', 'error', '-y', '-ss', '%.3f' % max(0, t), '-i', str(path), '-frames:v', '1', '-vf', vf,
             '-q:v', '2', str(out)], timeout=timeout)
    return r.returncode == 0 and Path(out).is_file()


def img_url(p):
    key = secrets.token_hex(6)
    IMGS[key] = str(p)
    return '/api/img/' + key


IMGS = {}


def clean_vargs(vargs):
    """Nur Bild-Einstellungen (ohne 2-Pass), damit ein Probestück kodiert werden kann."""
    out, skip = [], False
    for i, a in enumerate(vargs):
        if skip:
            skip = False
            continue
        a = str(a)
        if a in ('-pass', '-passlogfile'):
            skip = True
            continue
        if i > 0 and str(vargs[i - 1]) == '-x265-params':
            a = ':'.join(x for x in a.split(':') if not x.startswith(('pass=', 'stats=')))
            if not a:
                out.pop()
                continue
        out.append(a)
    return out


def encode_sample(e, vargs, t, seg, out, exe=None):
    cmd = [exe or FFMPEG, '-hide_banner', '-v', 'error', '-y', '-ss', '%.3f' % t, '-i', e['path'], '-t', str(seg), '-map', '0:v:0'] + \
        clean_vargs(vargs) + ['-an', '-sn', '-dn', str(out)]
    r = run(cmd, timeout=1800, cwd=str(STAGE))
    if r.returncode != 0:
        raise ValueError('Probestück konnte nicht kodiert werden: ' + r.stderr.decode('utf-8', 'replace')[-300:])


def measure(e, enc, t, seg, w, h, out_hdr=False):
    tm = (TONEMAP + ',') if e.get('hdr') and FILTERS['zscale'] else ''
    td = (TONEMAP + ',') if out_hdr and FILTERS['zscale'] else ''
    sc = 'scale=%d:%d:flags=bicubic,format=yuv420p,setpts=PTS-STARTPTS' % (w, h)
    if FILTERS['libvmaf']:
        log = STAGE / ('vmaf-%s.json' % secrets.token_hex(4))
        lav = '[0:v]%s%s[d];[1:v]%s%s[r];[d][r]libvmaf=log_fmt=json:log_path=%s:n_threads=%d' % (
            td, sc, tm, sc, log.name, max(2, (os.cpu_count() or 4) // 2))
        r = run([FFMPEG, '-hide_banner', '-v', 'error', '-i', str(enc), '-ss', '%.3f' % t, '-t', str(seg), '-i', e['path'], '-lavfi', lav,
                 '-f', 'null', '-'], timeout=3600, cwd=str(STAGE))
        try:
            data = json.loads(log.read_text(encoding='utf-8'))
            return round(fnum(data['pooled_metrics']['vmaf']['mean']), 2), 'vmaf'
        except (OSError, ValueError, KeyError):
            if r.returncode != 0:
                raise ValueError('VMAF-Messung fehlgeschlagen: ' + r.stderr.decode('utf-8', 'replace')[-200:])
    lav = '[0:v]%s%s[d];[1:v]%s%s[r];[d][r]ssim' % (td, sc, tm, sc)
    r = run([FFMPEG, '-hide_banner', '-i', str(enc), '-ss', '%.3f' % t, '-t', str(seg), '-i', e['path'], '-lavfi', lav, '-f', 'null', '-'],
            timeout=3600)
    m = re.findall(r'All:([0-9.]+)', r.stderr.decode('utf-8', 'replace'))
    if not m:
        raise ValueError('Messung fehlgeschlagen')
    ssim = fnum(m[-1])
    return round(max(0.0, min(100.0, 100 - (1 - ssim) * 450)), 2), 'ssim'


def task_vmaf(tid, e, vargs, fracs, seg):
    T = TASKS[tid]
    dur = e.get('dur') or 0
    seg = min(seg, max(2, dur / 6)) if dur else seg
    W = min(1920, e.get('w') or 1920) // 2 * 2
    H = int(round(W * (e.get('h') or 1080) / max(1, e.get('w') or 1920) / 2)) * 2
    samples, bits, secs = [], 0, 0
    out_hdr = bool(e.get('hdr')) and 'bt2020' in ' '.join(map(str, vargs))
    for i, f in enumerate(fracs):
        t = max(0, dur * f - seg / 2) if dur else 0
        enc = STAGE / ('probe-%s-%d.mkv' % (tid, i))
        T['phase'] = 'Kodiere Probestück %d von %d' % (i + 1, len(fracs))
        T['pct'] = round(i / len(fracs) * 100 + 5)
        encode_sample(e, vargs, t, seg, enc)
        bits += enc.stat().st_size * 8
        secs += seg
        T['phase'] = 'Messe Probestück %d von %d' % (i + 1, len(fracs))
        T['pct'] = round((i + .55) / len(fracs) * 100)
        v, method = measure(e, enc, t, seg, W, H, out_hdr)
        b, a = STAGE / ('pb-%s-%d.jpg' % (tid, i)), STAGE / ('pa-%s-%d.jpg' % (tid, i))
        grab(e['path'], t + seg / 2, b, frame_vf(e, W))
        grab(enc, seg / 2, a, ('%s,' % TONEMAP if out_hdr and FILTERS['zscale'] else '') +
             'scale=%d:%d:flags=bicubic' % (W, H))
        samples.append({'frac': f, 'v': v, 'before': img_url(b), 'after': img_url(a)})
        T['method'] = method
    T['result'] = {'vmaf': round(sum(s['v'] for s in samples) / len(samples), 2), 'samples': samples, 'kbps': round(bits / max(secs, .1) / 1000),
                   'method': T.get('method', 'vmaf')}
    T['pct'], T['state'] = 100, 'fertig'


def task_abshot(tid, e, vargs, frac):
    T = TASKS[tid]
    dur = e.get('dur') or 0
    t = max(0, dur * frac - 1) if dur else 0
    W = min(1920, e.get('w') or 1920) // 2 * 2
    H = int(round(W * (e.get('h') or 1080) / max(1, e.get('w') or 1920) / 2)) * 2
    T['phase'], T['pct'] = 'Kodiere Probestück mit deinen Einstellungen …', 20
    enc = STAGE / ('ab-%s.mkv' % tid)
    encode_sample(e, vargs, t, 2, enc)
    b, a = STAGE / ('ab-%s-b.jpg' % tid), STAGE / ('ab-%s-a.jpg' % tid)
    grab(e['path'], t + 1, b, frame_vf(e, W))
    grab(enc, 1, a, ('%s,' % TONEMAP if e.get('hdr') and FILTERS['zscale'] and 'bt2020' in ' '.join(map(str, vargs)) else '') +
         'scale=%d:%d:flags=bicubic' % (W, H))
    T['result'] = {'before': img_url(b), 'after': img_url(a), 't': t + 1, 'kbps': round(enc.stat().st_size * 8 / 2 / 1000)}
    T['pct'], T['state'] = 100, 'fertig'


# ---------- Ziel „Qualität“: kleinste Datei, die die Wunsch-Qualität (VMAF) erreicht ----------
def set_q(vargs, q):
    out = [str(a) for a in vargs]
    for i in range(len(out) - 1):
        if out[i] in ('-crf', '-cq', '-global_quality', '-qp_i'):
            out[i + 1] = str(q)
        elif out[i] == '-qp_p':
            out[i + 1] = str(q + 2)
    return out


def task_qsearch(tid, e, vargs, target, start=23, slot='cpu', fracs=(.2, .5, .8), seg=6, qmin=12, qmax=40, tries=5):
    """Probestücke mit verschiedenen CRF/QP kodieren, mit VMAF messen und die höchste Stufe (= kleinste Datei) nehmen,
    die das Ziel erreicht. Gewertet wird 60 % Mittelwert + 40 % schlechtestes Stück, damit auch dunkle/schnelle Szenen halten."""
    T = TASKS[tid]
    dur = e.get('dur') or 0
    seg = min(seg, max(2, dur / 6)) if dur else seg
    W = min(1920, e.get('w') or 1920) // 2 * 2
    H = int(round(W * (e.get('h') or 1080) / max(1, e.get('w') or 1920) / 2)) * 2
    out_hdr = bool(e.get('hdr')) and 'bt2020' in ' '.join(map(str, vargs))
    exe = FFMPEG_IGPU[0] if slot == 'gpu2' and FFMPEG_IGPU[0] else FFMPEG
    tried = {}

    def score(q):
        vals, bits = [], 0
        for i, f in enumerate(fracs):
            check_abort(T)
            T['phase'] = 'Teste Stufe %d · Probestück %d von %d' % (q, i + 1, len(fracs))
            t = max(0, dur * f - seg / 2) if dur else 0
            enc = STAGE / ('qs-%s-%d-%d.mkv' % (tid, q, i))
            encode_sample(e, set_q(vargs, q), t, seg, enc, exe)
            bits += enc.stat().st_size * 8
            v, method = measure(e, enc, t, seg, W, H, out_hdr)
            T['method'] = method
            enc.unlink(missing_ok=True)
            vals.append(v)
        avg = sum(vals) / len(vals)
        use = round(avg * .6 + min(vals) * .4, 2)
        tried[q] = {'q': q, 'v': use, 'avg': round(avg, 2), 'min': round(min(vals), 2), 'kbps': round(bits / (seg * len(fracs)) / 1000)}
        T['tried'] = sorted(tried.values(), key=lambda x: x['q'])
        return use

    q = max(qmin, min(qmax, int(start)))
    for n in range(tries):
        T['pct'] = round(n / tries * 100)
        v = score(q)
        ok = [x for x in tried.values() if x['v'] >= target]
        bad = [x for x in tried.values() if x['v'] < target]
        hi_ok = max((x['q'] for x in ok), default=None)
        lo_bad = min((x['q'] for x in bad), default=None)
        if hi_ok is not None and lo_bad is not None and lo_bad - hi_ok <= 1:
            break
        step = max(1, min(6, int(round(abs(v - target) / 1.2)) or 1))
        nq = q + step if v >= target else q - step
        if hi_ok is not None:
            nq = max(nq, hi_ok + 1)
        if lo_bad is not None:
            nq = min(nq, lo_bad - 1)
        nq = max(qmin, min(qmax, nq))
        if nq in tried or nq == q:
            break
        q = nq
    ok = [x for x in tried.values() if x['v'] >= target]
    best = max(ok, key=lambda x: x['q']) if ok else min(tried.values(), key=lambda x: x['q'])
    T['result'] = {'crf': best['q'], 'vmaf': best['v'], 'kbps': best['kbps'], 'reached': bool(ok), 'tried': T['tried'],
                   'method': T.get('method', 'vmaf')}
    T['pct'], T['state'] = 100, 'fertig'


# ---------- Hardware-Test: wie schnell sind Prozessor und Grafikkarten wirklich? ----------
BENCH_ARGS = {'libx265': ['-preset', 'slow', '-crf', '24'], 'libx264': ['-preset', 'slow', '-crf', '22'],
              'amf': ['-quality', 'quality', '-rc', 'cqp', '-qp_i', '24', '-qp_p', '26'], 'nvenc': ['-preset', 'p6', '-cq', '24'],
              'qsv': ['-preset', 'slow', '-global_quality', '24']}


def task_bench(tid, frames=120):
    T = TASKS[tid]
    src = STAGE / ('bench-1080p-%d.mkv' % frames)
    T['phase'] = 'Erzeuge Testbild (1080p) …'
    if not src.is_file():
        r = run([FFMPEG, '-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=1920x1080:r=25', '-vf', 'noise=alls=10:allf=t',
                 '-frames:v', str(frames), '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '12', '-pix_fmt', 'yuv420p', str(src)], timeout=300)
        if r.returncode != 0:
            raise ValueError('Testbild konnte nicht erzeugt werden')
    todo = [(w, fam) for w in WORKERS if w.get('ok') for fam in ('h265', 'h264')]
    res = {}
    for n, (w, fam) in enumerate(todo):
        check_abort(T)
        enc = w['enc'][fam]
        if not (HW.get(enc) or HW2.get(enc)):
            continue
        T['phase'] = 'Teste %s · %s' % (w['name'], 'H.265' if fam == 'h265' else 'H.264')
        T['pct'] = round(n / max(1, len(todo)) * 100)
        exe = FFMPEG_IGPU[0] if w['slot'] == 'gpu2' and FFMPEG_IGPU[0] else FFMPEG
        kind = enc if enc.startswith('lib') else enc.split('_')[-1]
        t0 = time.time()
        r = run([exe, '-hide_banner', '-v', 'error', '-y', '-i', str(src), '-c:v', enc] + BENCH_ARGS.get(kind, []) + ['-an', '-f', 'null', '-'],
                timeout=900)
        el = time.time() - t0
        if r.returncode == 0 and el > 0:
            res.setdefault(w['slot'], {'name': w['name'], 'kind': w['kind']})[fam] = round(frames / el, 1)
            res[w['slot']]['enc_' + fam] = enc
    conf = update_config(bench={'at': int(time.time()), 'res': res, 'cores': os.cpu_count() or 4})
    T['result'] = conf['bench']
    T['pct'], T['state'] = 100, 'fertig'


class Abort(Exception):
    """Aufgabe wurde vom Nutzer abgebrochen."""


def check_abort(T):
    if T is not None and T.get('cancel'):
        raise Abort()


UPD_REPO = 'Butchies/Butchies-butchies-video-converter'
UPD_CACHE = {'t': 0, 'r': None}
CLOSE_APP = [None]


def vtuple(v):
    return tuple(int(x) for x in re.findall(r'\d+', str(v))[:4]) or (0,)


def update_check(force=False):
    """Neueste Version auf GitHub (Releases v*) – höchstens alle 30 min neu fragen."""
    if not force and UPD_CACHE['r'] and time.time() - UPD_CACHE['t'] < 1800:
        return UPD_CACHE['r']
    req = urllib.request.Request('https://api.github.com/repos/%s/releases/latest' % UPD_REPO,
                                 headers={'Accept': 'application/vnd.github+json', 'User-Agent': 'Butchies-Video-Converter'})
    with urllib.request.urlopen(req, timeout=12) as r:
        d = json.loads(r.read().decode('utf-8'))
    tag = d.get('tag_name') or ''
    asset = next((a for a in d.get('assets') or [] if a.get('name', '').lower().endswith('.exe')), None)
    zasset = next((a for a in d.get('assets') or [] if a.get('name', '').lower().endswith('-update.zip')), None)
    def _ok(u):                                  # nur Dateien aus dem eigenen GitHub-Release laden
        return bool(u) and str(u).startswith('https://github.com/%s/releases/download/' % UPD_REPO)
    if asset and not _ok(asset.get('browser_download_url')):
        asset = None
    if zasset and not _ok(zasset.get('browser_download_url')):
        zasset = None
    res = {'current': VERSION, 'latest': tag.lstrip('v'), 'newer': vtuple(tag) > vtuple(VERSION), 'notes': (d.get('body') or '')[:4000],
           'url': asset and asset.get('browser_download_url'), 'size': asset and asset.get('size'), 'name': asset and asset.get('name'),
           'zip': zasset and zasset.get('browser_download_url'), 'zsize': zasset and zasset.get('size'),
           'page': d.get('html_url')}
    UPD_CACHE.update(t=time.time(), r=res)
    return res


def update_light(T, info):
    """Kleines Update: nur das Programm (ohne FFmpeg, ohne Installer) laden, nach dem Beenden einspielen und neu starten.
    Gibt False zurück, wenn das nicht geht (dann kommt das normale Setup)."""
    if os.name != 'nt' or not getattr(sys, 'frozen', False):
        return False
    app = Path(sys.executable).parent
    try:
        probe_f = app / ('.bvc-w-%d' % os.getpid())
        probe_f.write_text('x')
        probe_f.unlink()
    except OSError:
        return False                              # kein Schreibrecht im Programmordner -> Setup
    try:
        work = Path(tempfile.gettempdir()) / 'bvc-upd'
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        zp = work / 'update.zip'
        req = urllib.request.Request(info['zip'], headers={'User-Agent': 'Butchies-Video-Converter'})
        with urllib.request.urlopen(req, timeout=30) as r, open(zp, 'wb') as f:
            total = int(r.headers.get('Content-Length') or info.get('zsize') or 0)
            got = 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
                got += len(b)
                T['pct'] = round(got * 100 / total * .9, 1) if total else 0
                T['phase'] = 'Lade %.0f von %.0f MB' % (got / 1048576, total / 1048576)
        if total and got < total:
            raise ValueError('Download unvollständig')
        T['phase'] = 'Entpacke …'
        import zipfile
        new = work / 'neu'
        with zipfile.ZipFile(zp) as z:
            z.extractall(new)
        exe = 'Butchies_Video_Converter.exe'
        if not (new / exe).is_file():
            raise ValueError('Update-Paket unvollständig')
        zp.unlink()
        bat = work / 'update.bat'
        bat.write_text('\r\n'.join([
            '@echo off', 'set N=0', ':w',
            'tasklist /FI "IMAGENAME eq %s" 2>nul | find /I "%s" >nul' % (exe, exe),
            'if errorlevel 1 goto go', 'set /a N+=1', 'if %N% GEQ 40 taskkill /F /IM ' + exe + ' >nul 2>&1',
            'ping -n 2 127.0.0.1 >nul', 'goto w', ':go',
            'robocopy "%s" "%s" /E /R:5 /W:2 /NFL /NDL /NJH /NJS /NP >nul' % (new, app),
            'start "" "%s"' % (app / exe),
            'rmdir /S /Q "%s" >nul 2>&1' % new, '']), encoding='utf-8')
        T['phase'] = 'Starte neu …'
        subprocess.Popen(['cmd', '/c', str(bat)], close_fds=True, creationflags=0x08000000 | 0x00000008, cwd=str(work))
    except Exception as ex:  # noqa: BLE001
        T['phase'] = 'Kleines Update ging nicht (%s) – nehme das Setup' % str(ex)[:80]
        return False
    T['result'] = {'path': str(work), 'light': True}
    T['pct'], T['state'] = 100, 'fertig'
    if CLOSE_APP[0]:
        threading.Timer(1.5, CLOSE_APP[0]).start()
    return True


def task_update(tid):
    """Setup herunterladen, starten und das Programm schließen (Setup ersetzt die alte Version)."""
    T = TASKS[tid]
    info = update_check(True)
    if not info.get('newer') or not info.get('url'):
        raise ValueError('Kein neueres Update gefunden')
    dest = Path(tempfile.gettempdir()) / (Path(str(info.get('name') or '')).name or 'Butchies_Video_Converter-Setup.exe')
    tmp = dest.with_suffix('.part')
    req = urllib.request.Request(info['url'], headers={'User-Agent': 'Butchies-Video-Converter'})
    with urllib.request.urlopen(req, timeout=30) as r, open(tmp, 'wb') as f:
        total = int(r.headers.get('Content-Length') or info.get('size') or 0)
        got = 0
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
            got += len(b)
            T['pct'] = round(got * 100 / total, 1) if total else 0
            T['phase'] = 'Lade %.0f von %.0f MB' % (got / 1048576, total / 1048576)
    if total and got < total:
        raise ValueError('Download unvollständig')
    tmp.replace(dest)
    T['phase'] = 'Starte Installation …'
    if os.name == 'nt':
        subprocess.Popen([str(dest), '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CLOSEAPPLICATIONS'], close_fds=True, creationflags=0x00000008)
    T['result'] = {'path': str(dest)}
    T['pct'], T['state'] = 100, 'fertig'
    if CLOSE_APP[0]:
        threading.Timer(1.5, CLOSE_APP[0]).start()


def start_task(fn, *args):
    tid = secrets.token_hex(6)
    try:   # fertige Aufgaben (große Dateilisten!) nicht ewig im Speicher halten: nur die letzten 8 behalten
        done = [k for k, v in TASKS.items() if v.get('state') != 'läuft']
        for k in done[:-8]:
            TASKS.pop(k, None)
    except Exception:  # noqa: BLE001
        pass
    TASKS[tid] = {'id': tid, 'state': 'läuft', 'pct': 0, 'phase': 'Starte …'}

    def go():
        try:
            fn(tid, *args)
        except Abort:
            TASKS[tid].update(state='abgebrochen', phase='abgebrochen')
        except Exception as ex:  # noqa: BLE001
            TASKS[tid].update(state='fehler', error=str(ex))
    threading.Thread(target=go, daemon=True).start()
    return tid


# ---------- Ordner-Abgleich ----------
PARTIAL_EXT = ('.part', '.crdownload', '.!qb', '.tmp', '.partial', '.download', '.opdownload', '.teil')


def file_in_progress(path, name, st):
    """True, solange eine Datei vermutlich noch geschrieben wird (Download, Kopie, Umwandlung):
    Teil-Endung, vor weniger als 2 Minuten geändert oder unter Windows von einem anderen Programm gesperrt."""
    age = time.time() - st.st_mtime
    low = name.lower()
    if '.teil.' in low:
        # eigene Zwischendatei beim Umwandeln: nie ein fertiger Film. Liegengebliebene Reste (> 12 h, z. B. nach
        # Ruhezustand/Absturz) werden weggeräumt, sofern gerade kein Job daran schreibt.
        if age > 43200 and not any(str(j.get('tmp', '')) == str(path) for j in JOBS.values()):
            try:
                os.remove(path)
            except OSError:
                pass
        return True
    if low.endswith(PARTIAL_EXT):
        return age < 7200                     # alte, liegengebliebene Teil-Dateien zählen wieder (als auffällig)
    if age < 120:
        return True
    if os.name == 'nt' and age < 1800 and st.st_size > 0:
        import ctypes
        k = ctypes.WinDLL('kernel32', use_last_error=True)
        k.CreateFileW.restype = ctypes.c_void_p
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        h = k.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)   # GENERIC_READ, ohne Teilen
        if h is None or h == ctypes.c_void_p(-1).value:
            return ctypes.get_last_error() == 32                            # ERROR_SHARING_VIOLATION
        k.CloseHandle(h)
    return False


def scan(folder, limit=100000, T=None, recursive=True):
    """Ordner rekursiv einlesen. os.scandir liefert unter Windows die Größe gleich mit (schnell, auch übers Netzwerk/NAS).
    Fortschritt: jeder Unterordner bekommt einen gleichen Anteil vom Anteil seines Elternordners."""
    root = Path(folder)
    if not root.is_dir():
        raise ValueError('Ordner nicht gefunden')
    out, done, dirs, pending = [], [0.0], [0], []

    def walk(d, w):
        check_abort(T)
        if len(out) >= limit:
            return
        try:
            entries = list(os.scandir(d))
        except OSError:
            done[0] += w
            return
        subs = []
        for e in entries:
            try:
                if e.is_dir(follow_symlinks=False):
                    if e.name.lower() not in SKIP_DIRS:
                        subs.append(e.path)
                elif e.is_file(follow_symlinks=False):
                    p = Path(e.path)
                    st = e.stat()
                    if file_in_progress(e.path, e.name, st):
                        pending.append(e.name)
                        continue
                    out.append({'name': e.name, 'full': e.path, 'size': st.st_size, 'mt': int(st.st_mtime),
                                'path': root.name + '/' + str(p.relative_to(root)).replace('\\', '/')})
            except (OSError, ValueError):
                pass
        dirs[0] += len(subs) if recursive else 0
        share = w / (len(subs) + 1)
        done[0] += share
        if T is not None:
            T['pct'] = min(99, int(done[0] * 100))
            T['phase'] = '%s Dateien gefunden · %s' % (format(len(out), ',').replace(',', '.'), Path(d).name or str(d))
        if not recursive:
            done[0] += w - share
            return
        for sub in sorted(subs, key=str.lower):
            walk(sub, share)
    walk(root, 1.0)
    out.sort(key=lambda f: f['path'].lower())
    if T is not None:
        T['dirs'] = dirs[0]
        T['pending'] = pending[:50]
    return out


def space(path):
    """Freier/gesamter Speicher und Art des Laufwerks (lokal, USB, NAS/Netzwerk)."""
    p = str(path)
    kind = 'nas' if p.startswith('\\\\') or p.startswith('//') else 'local'
    if os.name == 'nt' and kind == 'local' and len(p) >= 2 and p[1] == ':':
        import ctypes
        t = ctypes.windll.kernel32.GetDriveTypeW(p[:2] + '\\')
        kind = {2: 'usb', 4: 'nas', 5: 'cd'}.get(t, 'local')
    try:
        u = shutil.disk_usage(p)
        return {'path': p, 'free': u.free, 'total': u.total, 'kind': kind}
    except OSError:
        return {'path': p, 'free': None, 'total': None, 'kind': kind}


SCAN_CACHE = HOME / 'scancache'


def scan_cache_file(folder, recursive):
    return SCAN_CACHE / (hashlib.sha1(('%s|%d' % (str(Path(folder)).lower(), bool(recursive))).encode('utf-8')).hexdigest()[:20] + '.json')


def task_scan(tid, folder, recursive=True):
    T = TASKS[tid]
    files = scan(folder, T=T, recursive=recursive)
    T['result'] = {'root': str(Path(folder)), 'files': files, 'dirs': T.get('dirs', 0), 'space': space(folder),
                   'pending': T.get('pending', [])}
    T['pct'], T['state'] = 100, 'fertig'
    try:                                      # merken -> beim nächsten Start sofort da (NAS nicht jedes Mal komplett lesen)
        SCAN_CACHE.mkdir(parents=True, exist_ok=True)
        f = scan_cache_file(folder, recursive)
        tmp = f.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(T['result'], t=int(time.time())), ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, f)
    except Exception:  # noqa: BLE001
        pass


# ---------- Gruppen-Name am Ende (z. B. „-WAYNE“) -> „Butchies-Groove“ ----------
GROUP_TAG = 'Butchies-Groove'
GROUPS = sorted(set("""
WvF DETAiLS ZeroTwo SiXTYNiNE WAYNE MGE 4SJ TVARCHiV RSG ZZGtv AIDA iNTENTiON DEFUSED EDITH FLUX NTb SPARKS GECKOS AMIABLE DRONES FGT EVO ION10
MZABI NOGRP TEPES CMRG KOGi PSA QxR SMURF TGx PECULATE NTG SiGMA BLUTONiUM HONE PLAYWEB SYNCOPY ETHEL GalaxyRG Tigole UTR LAMA FraMeSToR CtrlHD
DON EbP HiFi TayTO decibeL W4NK3R playHD BHDStudio KiNGS ROVERS CAKES GGEZ GGWP APEX TOMMY HDO RARBG YTS YIFY ELiTE MiNX TBS KILLERS DIMENSION
LOL AVS SVA FLEET CRiMSON BAMBOO VETO MTB BRiNK CiNEFiLE iFT ROCKETRACCOON GOSSIP DEMAND HiQVE VXT x0r PHOENiX Ralphy PSYCHD SKGTV NOSiViD
TOPKEK BiQ DUSKLiNE iMPERiUM PRiDEHD JFF SAiNT HDS KiNO EXQUiSiTE DSFM POE WDC TERMiNAL HQC DSG MOViE EXPiRED ROOR ZEST AiRLiNE FiDELiO
HAXE PTERODACTYL ENTiTY CiDER EAGLE EiSBAER WOMBAT MOOVEE THESHOW EMPiRE OCULAR DTone UNiVERSUM PL3X
""".split()), key=str.lower)
GRP_LOW = {g.lower() for g in GROUPS}
GRP_TAIL = re.compile(r'-([A-Za-z0-9][A-Za-z0-9.&_]{1,24})$')
GRP_BEFORE = re.compile(r'^(x26[45]|h\.?26[45]|hevc|avc|av1|xvid|divx|vc-?1|mpeg-?2|web(-?dl|rip)?|blu-?ray|bdrip|brrip|hdtv|dvdrip|remux|uhd|hdr(10)?|dv'
                        r'|\d{3,4}p|dts(-?hd)?|truehd|atmos|ac3|eac3|ddp?\d?|aac\d?|dl|ml|german|nf|amzn|dsnp|atvp|10bit)$', re.I)


def grp_of(stem, extra=()):
    """Gruppen-Name am Ende eines Dateinamens (ohne Endung) – nur wenn er bekannt ist oder direkt hinter Codec/Quelle steht."""
    if stem.lower().endswith('-' + GROUP_TAG.lower()):
        return None
    m = GRP_TAIL.search(stem)
    if not m:
        return None
    g, pre = m.group(1), stem[:m.start()]
    if g.lower() in GRP_LOW or g.lower() in {str(x).lower() for x in extra}:
        return g
    last = re.split(r'[\s._\[\]()]', pre)[-1] if pre else ''
    if GRP_BEFORE.match(last) or SCENE_RX.search(pre):
        return g
    return None


SCENE_RX = re.compile(r'(^|[\s._\-\[(])(2160p|1440p|1080p|720p|576p|480p|x26[45]|h\.?26[45]|hevc|web-?dl|webrip|bluray|bdrip|dvdrip|hdtv)(?=$|[\s._\-\])])', re.I)


def scene_like(stem):
    return bool(SCENE_RX.search(stem)) and not stem.lower().endswith('-' + GROUP_TAG.lower())


def grp_new(stem, mode='replace', tag=GROUP_TAG, extra=()):
    g = grp_of(stem, extra)
    if not g:
        # kein Gruppen-Name, aber typischer Film-Name (1080p, x265 …): eigenen Namen anhängen
        return stem + '-' + tag if mode == 'replace' and scene_like(stem) else stem
    base = stem[:-(len(g) + 1)]
    return base if mode == 'remove' else base + '-' + tag


# ---------- Eigene Filme merken (nur die werden umbenannt) ----------
OWN_FILE = HOME / 'own.json'
OWN_LOCK = threading.Lock()
STAMP = 'Butchies Video Converter AI'


def head_hash(path, n=1 << 20):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        h.update(f.read(n))
    return h.hexdigest()[:20]


def own_load():
    try:
        d = json.loads(OWN_FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def own_save(d):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = OWN_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(d[-50000:], ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, OWN_FILE)


def own_add(path, src=None):
    try:
        st = os.stat(path)
        rec = {'p': str(path), 'n': Path(path).name, 's': st.st_size, 'h': head_hash(path), 't': int(time.time())}
        if src:
            rec['src'] = str(src)
    except OSError:
        return
    with OWN_LOCK:
        d = [x for x in own_load() if not (x.get('s') == rec['s'] and x.get('h') == rec['h'])]
        d.append(rec)
        own_save(d)


def has_stamp(path):
    try:
        r = run([FFPROBE, '-v', 'error', '-show_entries', 'format_tags', '-of', 'default=nw=1', str(path)], timeout=20)
        return STAMP.lower() in r.stdout.decode('utf-8', 'replace').lower()
    except Exception:  # noqa: BLE001
        return False


def task_grpscan(tid, folder, mode, tag, extra):
    """Ordner nach Filmen mit fremdem Gruppen-Namen durchsuchen und erkennen, welche das Programm selbst umgewandelt hat
    (gemerkt: Größe + Fingerabdruck der ersten 1 MB, oder unsichtbarer Vermerk in der Datei)."""
    T = TASKS[tid]
    files = scan(folder, T=T)
    db = grpdb_load()
    seen_new = 0
    by_size = {}
    for x in own_load():
        by_size.setdefault(x.get('s'), []).append(x)
    cands = []
    for f in files:
        stem, ext = os.path.splitext(f['name'])
        if ext.lower() not in VIDEXT:
            continue
        g = grp_of(stem, extra)
        if g or (mode == 'replace' and scene_like(stem)):
            cands.append((f, stem, ext, g or ''))
    res = []
    for i, (f, stem, ext, g) in enumerate(cands):
        check_abort(T)
        T['pct'], T['phase'] = 50 + round(i / max(1, len(cands)) * 50), 'Prüfe ' + f['name']
        mine, why = False, ''
        key = f['full']
        try:
            mt = int(os.stat(key).st_mtime)
        except OSError:
            mt = 0
        old = db.get(key)
        if old and old.get('s') == f['size'] and old.get('m') == mt and 'mine' in old:
            mine, why = old['mine'], old.get('why', '')
            res.append({'full': f['full'], 'path': f['path'], 'name': f['name'], 'size': f['size'], 'group': g,
                        'new': grp_new(stem, mode, tag, extra) + ext, 'mine': mine, 'why': why})
            continue
        seen_new += 1
        if f['size'] in by_size:
            try:
                hh = head_hash(f['full'])
                if any(x.get('h') == hh for x in by_size[f['size']]):
                    mine, why = True, 'gemerkt'
            except OSError:
                pass
        if not mine and has_stamp(f['full']):
            mine, why = True, 'Vermerk in der Datei'
        db[key] = {'s': f['size'], 'm': mt, 'mine': mine, 'why': why}
        res.append({'full': f['full'], 'path': f['path'], 'name': f['name'], 'size': f['size'], 'group': g,
                    'new': grp_new(stem, mode, tag, extra) + ext, 'mine': mine, 'why': why})
    # alle Dateien des Ordners in der Datenbank merken (auch ohne Gruppen-Namen) -> „neu seit dem letzten Mal“
    pre = str(folder)
    before = sum(1 for k in db if k.startswith(pre))
    for f in files:
        if f['full'] not in db:
            db[f['full']] = {'s': f['size']}
    live = {f['full'] for f in files}
    for k in [k for k in db if k.startswith(pre) and k not in live]:
        del db[k]
    grpdb_save(db)
    T['result'] = {'root': str(folder), 'items': res, 'total': len(files), 'db': sum(1 for k in db if k.startswith(pre)),
                   'newfiles': max(0, sum(1 for k in db if k.startswith(pre)) - before) if before else 0, 'checked': seen_new, 'first': not before}
    T['pct'], T['state'] = 100, 'fertig'


GRPDB_FILE = HOME / 'grpdb.json'


def grpdb_load():
    try:
        d = json.loads(GRPDB_FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def grpdb_save(d):
    try:
        HOME.mkdir(parents=True, exist_ok=True)
        tmp = GRPDB_FILE.with_suffix('.tmp')
        tmp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, GRPDB_FILE)
    except OSError:
        pass


UNDO_FILE = HOME / 'rename_undo.json'


def grp_rename(items):
    """Umbenennen im selben Ordner. Gleichnamige Begleitdateien (.nfo, .srt, -poster.jpg …) werden mit umbenannt.
    Merkt sich alles für „Rückgängig“."""
    done, errs = [], []
    for it in items:
        src = Path(str(it.get('full', '')))
        new = str(it.get('new', ''))
        if not src.is_file() or not new or any(c in new for c in '\\/:*?"<>|'):
            errs.append({'name': src.name, 'error': 'ungültig'})
            continue
        dst = src.with_name(new)
        if dst.exists():
            errs.append({'name': src.name, 'error': 'Ziel gibt es schon'})
            continue
        try:
            old_stem, new_stem = src.stem, dst.stem
            side = [x for x in src.parent.iterdir() if x != src and x.is_file() and x.name.startswith(old_stem) and len(x.name) > len(old_stem)
                    and x.name[len(old_stem)] in '.-_']
            src.rename(dst)
            done.append([str(src), str(dst)])
            for x in side:
                nx = x.with_name(new_stem + x.name[len(old_stem):])
                if not nx.exists():
                    x.rename(nx)
                    done.append([str(x), str(nx)])
        except OSError as ex:
            errs.append({'name': src.name, 'error': str(ex)})
    if done:
        with OWN_LOCK:
            d = own_load()
            mp = dict((a, b) for a, b in done)
            for x in d:
                if x.get('p') in mp:
                    x['p'], x['n'] = mp[x['p']], Path(mp[x['p']]).name
            own_save(d)
        try:
            UNDO_FILE.write_text(json.dumps({'t': int(time.time()), 'done': done}, ensure_ascii=False), encoding='utf-8')
        except OSError:
            pass
    return {'renamed': len([1 for a, b in done if Path(a).suffix.lower() in VIDEXT]), 'files': len(done), 'errors': errs}


SUF_RX = re.compile(r' \((Schärfe \+ Ton|Schärfe|Ton)\)(?=\.[^.\\/]+$)', re.I)


def unsuffix(dirs):
    """Dateien mit „ (Ton)“ / „ (Schärfe)“ / „ (Schärfe + Ton)“ im Namen wieder normal benennen."""
    roots = set()
    for x in list(dirs or []) + [str(outdir())]:
        if x:
            roots.add(str(x))
    for e in act_read(20000):
        p = str(e.get('path') or '')
        if p and SUF_RX.search(Path(p).name):
            roots.add(str(Path(p).parent))
    items = []
    seen = set()
    for r in roots:
        try:
            for f in Path(r).rglob('*'):
                if f.suffix.lower() in VIDEXT and SUF_RX.search(f.name) and str(f) not in seen and f.is_file():
                    seen.add(str(f))
                    items.append({'full': str(f), 'new': SUF_RX.sub('', f.name)})
        except OSError:
            pass
    r = grp_rename(items) if items else {'renamed': 0, 'files': 0, 'errors': []}
    r['found'] = len(items)
    return r


def grp_undo():
    try:
        u = json.loads(UNDO_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'undone': 0, 'errors': [{'name': '', 'error': 'Nichts zum Rückgängigmachen'}]}
    n, errs = 0, []
    for a, b in reversed(u.get('done', [])):
        try:
            if Path(b).exists() and not Path(a).exists():
                Path(b).rename(a)
                n += 1
        except OSError as ex:
            errs.append({'name': Path(b).name, 'error': str(ex)})
    UNDO_FILE.unlink(missing_ok=True)
    return {'undone': n, 'errors': errs}


def task_hash(tid, paths):
    T = TASKS[tid]
    res = {}
    for i, p in enumerate(paths):
        if T.get('cancel'):
            T['result'] = res
            raise Abort()
        T['pct'], T['phase'] = round(i / max(1, len(paths)) * 100), Path(p).name
        try:
            res[p] = quick_hash(p)
        except OSError:
            res[p] = None
    T['result'] = res
    T['pct'], T['state'] = 100, 'fertig'


def quick_hash(path):
    h = hashlib.sha256()
    size = os.path.getsize(path)
    with open(path, 'rb') as f:
        h.update(f.read(4 << 20))
        if size > 8 << 20:
            f.seek(size - (4 << 20))
            h.update(f.read(4 << 20))
    h.update(str(size).encode())
    return h.hexdigest()[:16]


# ---------- Abgleich: Qualität der Kopie gegenüber dem Original ----------
CMPQ_FILE = HOME / 'cmpq.json'
CMPQ_LOCK = threading.Lock()
CMPQ = {'d': None}


def cmpq_db():
    if CMPQ['d'] is None:
        try:
            d = json.loads(CMPQ_FILE.read_text(encoding='utf-8'))
            CMPQ['d'] = d if isinstance(d, dict) and isinstance(d.get('i'), dict) else {'i': {}, 'v': {}}
        except (OSError, ValueError):
            CMPQ['d'] = {'i': {}, 'v': {}}
        CMPQ['d'].setdefault('v', {})
        for k in [k for k, v in CMPQ['d']['i'].items() if not isinstance(v, dict) or v.get('err')]:
            CMPQ['d']['i'].pop(k, None)       # alte gemerkte Fehler (z. B. NAS kurz weg) neu versuchen
    return CMPQ['d']


def cmpq_save():
    with CMPQ_LOCK:
        d = cmpq_db()
        for k in ('i', 'v'):                     # nicht endlos wachsen lassen
            if len(d[k]) > 20000:
                for x in list(d[k])[:len(d[k]) - 20000]:
                    d[k].pop(x, None)
        try:
            HOME.mkdir(parents=True, exist_ok=True)
            tmp = CMPQ_FILE.with_suffix('.tmp')
            tmp.write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
            os.replace(tmp, CMPQ_FILE)
        except OSError:
            pass


def fkey(p):
    st = os.stat(p)
    return '%s|%d|%d' % (p, st.st_size, int(st.st_mtime))


class NetGone(Exception):
    """NAS/Netzwerk gerade nicht erreichbar – später noch einmal versuchen, nichts merken."""


def net_retry(fn, *a, tries=3, T=None):
    """Kurze Netzwerk-Aussetzer (z. B. WinError 1231/53/64 bei der NAS) abfangen: bis zu 3 Versuche mit Pause."""
    for i in range(tries):
        try:
            return fn(*a)
        except OSError as ex:
            if isinstance(ex, FileNotFoundError) and a and os.path.isdir(os.path.dirname(str(a[0]))):
                raise                            # Ordner erreichbar, Datei wirklich weg
            if i == tries - 1:
                raise NetGone(str(ex)) from ex
            if T is not None:
                T['phase'] = 'Netzwerk/NAS hakt – neuer Versuch in %d s …' % (3 * (i + 1))
            time.sleep(3 * (i + 1))
            check_abort(T)


def qinfo(p, T=None):
    """Kurzinfo für den Qualitätsvergleich (gemerkt, solange Größe + Datum gleich bleiben).
    Fehler werden NICHT gemerkt (bei der NAS sind sie meist nur kurz)."""
    k = net_retry(fkey, p, T=T)
    d = cmpq_db()
    if k in d['i']:
        return d['i'][k]
    size = net_retry(os.path.getsize, p, T=T)
    e = None
    for i in range(2):
        try:
            e = probe(p)
            break
        except (ValueError, subprocess.TimeoutExpired) as ex:
            try:
                os.stat(p)                       # Datei noch da? Dann ist sie wirklich nicht lesbar
            except OSError as ex2:
                raise NetGone(str(ex2)) from ex2
            if i == 1:
                return {'err': str(ex) if isinstance(ex, ValueError) else 'Prüfung dauerte zu lange'}
            time.sleep(2)
    tot = size * 8 / 1000 / e['dur'] if e['dur'] else 0
    r = {'w': e['w'], 'h': e['h'], 'dur': e['dur'], 'fps': e['fps'], 'hdr': e['hdr'], 'vc': e['vcodec'], 'bits': e['bits'],
         'kbps': int(max(0, tot - e['akbps'])) if tot else 0, 'akbps': e['akbps'],
         'audio': [{'c': a['codec'], 'ch': a['ch'], 'l': a['lang']} for a in e['tracks']['audio']],
         'subs': [s['lang'] for s in e['tracks']['subs']], 'chap': e['tracks']['chapters']}
    with CMPQ_LOCK:
        d['i'][k] = r
    return r


def measure_pair(ref, ia, dist, ib, t, seg, w, h):
    """Misst ein Stück der Kopie (dist) gegen dasselbe Stück vom Original (ref) – VMAF, sonst SSIM."""
    tr = (TONEMAP + ',') if ia.get('hdr') and FILTERS['zscale'] else ''
    td = (TONEMAP + ',') if ib.get('hdr') and FILTERS['zscale'] else ''
    sc = 'scale=%d:%d:flags=bicubic,format=yuv420p,setpts=PTS-STARTPTS' % (w, h)
    ins = ['-ss', '%.3f' % t, '-t', str(seg), '-i', dist, '-ss', '%.3f' % t, '-t', str(seg), '-i', ref]
    if FILTERS['libvmaf']:
        log = STAGE / ('vmafp-%s.json' % secrets.token_hex(4))
        lav = '[0:v:0]%s%s[d];[1:v:0]%s%s[r];[d][r]libvmaf=log_fmt=json:log_path=%s:n_threads=%d' % (
            td, sc, tr, sc, log.name, max(2, (os.cpu_count() or 4) // 2))
        r = run([FFMPEG, '-hide_banner', '-v', 'error'] + ins + ['-lavfi', lav, '-f', 'null', '-'], timeout=1800, cwd=str(STAGE))
        try:
            data = json.loads(log.read_text(encoding='utf-8'))
            log.unlink(missing_ok=True)
            return round(fnum(data['pooled_metrics']['vmaf']['mean']), 2), 'vmaf'
        except (OSError, ValueError, KeyError):
            if r.returncode != 0:
                raise ValueError('VMAF-Messung fehlgeschlagen: ' + r.stderr.decode('utf-8', 'replace')[-200:])
    lav = '[0:v:0]%s%s[d];[1:v:0]%s%s[r];[d][r]ssim' % (td, sc, tr, sc)
    r = run([FFMPEG, '-hide_banner'] + ins + ['-lavfi', lav, '-f', 'null', '-'], timeout=1800)
    m = re.findall(r'All:([0-9.]+)', r.stderr.decode('utf-8', 'replace'))
    if not m:
        raise ValueError('Messung fehlgeschlagen')
    return round(max(0.0, min(100.0, 100 - (1 - fnum(m[-1])) * 450)), 2), 'ssim'


def task_cmpq(tid, pairs, deep=False, fracs=(.12, .3, .5, .7, .88), seg=4):
    """pairs = [[original, kopie], …]. Schnell: Auflösung/Codec/Bitrate/Ton/Untertitel beider Dateien.
    deep: zusätzlich echte Bild-Qualität (VMAF) der Kopie gegenüber dem Original an 5 Stellen."""
    T = TASKS[tid]
    res = T['result'] = {}
    n = max(1, len(pairs))
    dirty = 0
    for i, (a, b) in enumerate(pairs):
        if T.get('cancel'):
            if dirty:
                cmpq_save()
            raise Abort()
        T['pct'] = round(i / n * 100)
        T['phase'] = '%d von %d · %s' % (i + 1, len(pairs), Path(b).name)
        out = {}
        try:
            ia, ib = qinfo(a, T), qinfo(b, T)
            out = {'a': ia, 'b': ib}
            dirty += 1
            if deep and not ia.get('err') and not ib.get('err'):
                vk = net_retry(fkey, a, T=T) + '>' + net_retry(fkey, b, T=T)
                d = cmpq_db()
                if vk not in d['v']:
                    if abs((ia['dur'] or 0) - (ib['dur'] or 0)) > 3:
                        d['v'][vk] = {'err': 'unterschiedlich lang (%d s) – Bilder lassen sich nicht vergleichen' % abs(ia['dur'] - ib['dur'])}
                    else:
                        dur = min(ia['dur'], ib['dur'])
                        sg = min(seg, max(1, dur / 8)) if dur else seg
                        W = min(1920, ia['w'] or 1920) // 2 * 2
                        H = int(round(W * (ia['h'] or 1080) / max(1, ia['w'] or 1920) / 2)) * 2
                        vals, meth = [], 'vmaf'
                        for j, f in enumerate(fracs):
                            check_abort(T)
                            T['pct'] = round((i + j / len(fracs)) / n * 100)
                            T['phase'] = '%d von %d · Stelle %d von %d · %s' % (i + 1, len(pairs), j + 1, len(fracs), Path(b).name)
                            v, meth = measure_pair(a, ia, b, ib, max(0, dur * f - sg / 2), sg, W, H)
                            vals.append(v)
                        avg = sum(vals) / len(vals)
                        d['v'][vk] = {'v': round(avg, 2), 'min': round(min(vals), 2), 'm': meth, 'n': vals, 't': int(time.time())}
                        if avg < 35:
                            d['v'][vk]['err'] = 'Bilder passen nicht zusammen (anderer Schnitt oder Versatz?)'
                    cmpq_save()
                out['q'] = d['v'][vk]
        except Abort:
            raise
        except FileNotFoundError:
            out = {'err': 'Datei ist nicht mehr vorhanden (gelöscht oder umbenannt?)'}
        except NetGone:
            out = {'net': True, 'err': 'NAS/Netzwerk gerade nicht erreichbar – wird gleich noch einmal versucht'}
        except OSError as ex:
            out = {'net': True, 'err': 'NAS/Netzwerk gerade nicht erreichbar – wird gleich noch einmal versucht (%s)' % ex.__class__.__name__}
        except Exception as ex:  # noqa: BLE001
            out['err'] = str(ex)
        res[a + '|' + b] = out
    if dirty:
        cmpq_save()
    T['pct'], T['state'] = 100, 'fertig'


def cmpq_cached(pairs):
    """Was schon gemessen wurde, ohne etwas neu zu lesen."""
    d, out = cmpq_db(), {}
    for a, b in pairs:
        try:
            ka, kb = fkey(a), fkey(b)
        except OSError:
            continue
        if ka in d['i'] and kb in d['i']:
            o = {'a': d['i'][ka], 'b': d['i'][kb]}
            if ka + '>' + kb in d['v']:
                o['q'] = d['v'][ka + '>' + kb]
            out[a + '|' + b] = o
    return out


def frame_bits(path):
    r = run([FFPROBE, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)], timeout=30)
    dur = fnum(r.stdout.decode().strip())
    if dur <= 0:
        return None
    bits = ''
    for f in (.2, .5, .8):
        r = run([FFMPEG, '-hide_banner', '-v', 'error', '-ss', '%.2f' % (dur * f), '-i', str(path), '-frames:v', '1',
                 '-vf', 'scale=8:8:flags=area,format=gray', '-f', 'rawvideo', '-'], timeout=60)
        px = list(r.stdout[:64])
        if len(px) < 64:
            return None
        m = sum(px) / 64
        bits += ''.join('1' if v > m else '0' for v in px)
    return bits


def task_fp(tid, paths):
    T = TASKS[tid]
    res = {}
    for i, p in enumerate(paths):
        if T.get('cancel'):
            T['result'] = res
            raise Abort()
        T['pct'] = round(i / max(1, len(paths)) * 100)
        T['phase'] = Path(p).name
        try:
            res[p] = frame_bits(p)
        except Exception:  # noqa: BLE001
            res[p] = None
    T['result'] = res
    T['pct'], T['state'] = 100, 'fertig'


def recycle(path):
    """In den Windows-Papierkorb verschieben (rückholbar)."""
    if os.name != 'nt':
        raise OSError('Papierkorb nur unter Windows')
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [('hwnd', wintypes.HWND), ('wFunc', wintypes.UINT), ('pFrom', wintypes.LPCWSTR), ('pTo', wintypes.LPCWSTR),
                    ('fFlags', ctypes.c_ushort), ('fAnyOperationsAborted', wintypes.BOOL), ('hNameMappings', ctypes.c_void_p),
                    ('lpszProgressTitle', wintypes.LPCWSTR)]
    op = SHFILEOPSTRUCTW(None, 3, str(path) + '\0', None, 0x0040 | 0x0010 | 0x0004 | 0x0400, False, None, None)  # DELETE, ALLOWUNDO|NOCONFIRM|SILENT|NOERRORUI
    if ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) != 0 or op.fAnyOperationsAborted:
        raise OSError('konnte nicht in den Papierkorb')


DEL_FILE = HOME / 'deleted.json'
DEL_LOCK = threading.Lock()


def del_log_load():
    try:
        d = json.loads(DEL_FILE.read_text(encoding='utf-8'))
        return d if isinstance(d, list) else []
    except (OSError, ValueError):
        return []


def del_log_save(d):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = DEL_FILE.with_suffix('.tmp')
    tmp.write_text(json.dumps(d[-5000:], ensure_ascii=False), encoding='utf-8')
    os.replace(tmp, DEL_FILE)


def del_log_add(e):
    with DEL_LOCK:
        d = del_log_load()
        d.append(e)
        del_log_save(d)


def recycle_ok(path):
    """Windows-Papierkorb gibt es nur auf lokalen Laufwerken – auf NAS/Netzlaufwerken wäre Löschen endgültig!"""
    if os.name != 'nt':
        return False
    sp = str(path)
    if sp.startswith('\\\\'):
        return False
    try:
        import ctypes
        return ctypes.windll.kernel32.GetDriveTypeW(os.path.splitdrive(sp)[0] + '\\') == 3   # DRIVE_FIXED
    except Exception:  # noqa: BLE001
        return False


def verify_pair(it):
    """Kurzer Abgleich vor dem Löschen eines Originals: ist die neue Datei da, fertig, nicht winzig und gleich lang?"""
    try:
        src = Path(fpath(it.get('fid'))['path'])
        out = Path(str(it.get('out') or ''))
        if not src.is_file():
            return {'ok': False, 'why': 'Original nicht mehr da'}
        if not out.is_file():
            return {'ok': False, 'why': 'neue Datei fehlt'}
        if str(out).lower().replace('/', '\\') == str(src).lower().replace('/', '\\'):
            return {'ok': False, 'why': 'neue Datei ist das Original selbst'}
        if '.teil.' in out.name.lower():
            return {'ok': False, 'why': 'neue Datei ist noch unfertig'}
        osz, ssz = out.stat().st_size, src.stat().st_size
        if osz < 1024 * 1024:
            return {'ok': False, 'why': 'neue Datei ist zu klein'}
        sd = fnum(it.get('dur')) or fnum(probe(src).get('dur'))
        od = fnum(probe(out).get('dur'))
        if sd and abs(sd - od) > max(5.0, sd * 0.01):
            return {'ok': False, 'why': 'Länge weicht ab (%d s statt %d s)' % (od, sd)}
        return {'ok': True, 'src': str(src), 'osz': osz, 'ssz': ssz}
    except Exception as ex:  # noqa: BLE001
        return {'ok': False, 'why': str(ex)[:120]}


def delete_items(items):
    res = []
    for it in items:
        p = Path(it.get('path', ''))
        try:
            if not p.is_file():
                raise OSError('Datei nicht gefunden')
            size = p.stat().st_size
            if it.get('protect') or not recycle_ok(p):    # nie endgültig löschen: Netzlaufwerk/ohne Papierkorb -> Ordner „_Papierkorb“
                root = Path(it['root']) if it.get('root') else p.parent
                rel = p.relative_to(root) if str(p).startswith(str(root)) else Path(p.name)
                dest = unique_path((root / '_Papierkorb' / rel).parent, p.name)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(p), str(dest))
                res.append({'path': str(p), 'ok': True, 'moved': str(dest)})
                del_log_add({'from': str(p), 'to': str(dest), 'name': p.name, 'size': size, 't': int(time.time())})
                act_log('gelöscht', p.name, p, size, by=it.get('by') or 'unbekannt', where='Ordner _Papierkorb', to=str(dest))
            else:
                recycle(p)
                res.append({'path': str(p), 'ok': True, 'recycled': True})
                del_log_add({'from': str(p), 'to': '', 'name': p.name, 'size': size, 't': int(time.time())})
                act_log('gelöscht', p.name, p, size, by=it.get('by') or 'unbekannt', where='Windows-Papierkorb')
        except Exception as ex:  # noqa: BLE001
            res.append({'path': str(p), 'ok': False, 'error': str(ex)})
    return res


def win_bin_list():
    """Inhalt des Windows-Papierkorbs (nur Videos): [{id,name,dir,size,date}]."""
    if os.name != 'nt':
        return []
    ps = ('[Console]::OutputEncoding=[Text.Encoding]::UTF8;$sh=New-Object -ComObject Shell.Application;$rb=$sh.Namespace(10);$o=@();'
          'foreach($i in $rb.Items()){$e=[IO.Path]::GetExtension([string]$i.Path);$n=[string]$i.Name;'
          'if($e -and -not $n.EndsWith($e,[StringComparison]::OrdinalIgnoreCase)){$n+=$e};'
          '$o+=[pscustomobject]@{id=[string]$i.Path;name=$n;dir=[string]$rb.GetDetailsOf($i,1);size=[int64]$i.Size;date=[string]$rb.GetDetailsOf($i,2)}};'
          'ConvertTo-Json -InputObject @($o) -Compress')
    try:
        r = run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], timeout=90)
        d = json.loads(r.stdout.decode('utf-8', 'replace').strip() or '[]')
    except Exception:  # noqa: BLE001
        return []
    out = []
    for x in d if isinstance(d, list) else []:
        if Path(str(x.get('name', ''))).suffix.lower() in VIDEXT:
            x['dir'] = re.sub(r'[\u200e\u200f\u202a-\u202e]', '', str(x.get('dir', '')))
            x['date'] = re.sub(r'[\u200e\u200f\u202a-\u202e]', '', str(x.get('date', '')))
            out.append(x)
    return out


def win_bin_restore(ids):
    if os.name != 'nt' or not ids:
        return []
    tmp = Path(tempfile.gettempdir()) / ('bvc-undel-%d.json' % os.getpid())
    tmp.write_text(json.dumps(list(ids), ensure_ascii=False), encoding='utf-8')
    ps = ("$ids=@(Get-Content -Raw -Encoding UTF8 -LiteralPath '%s'|ConvertFrom-Json);$sh=New-Object -ComObject Shell.Application;$rb=$sh.Namespace(10);"
          "foreach($i in $rb.Items()){if($ids -contains [string]$i.Path){$i.InvokeVerb('undelete')}}" % str(tmp).replace("'", "''"))
    try:
        run(['powershell', '-NoProfile', '-NonInteractive', '-Command', ps], timeout=300)
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
    return [i for i in ids]


def deleted_list(roots, with_win=True):
    """Alles, was das Programm gelöscht hat und sich zurückholen lässt."""
    items, seen = [], set()
    for e in reversed(del_log_load()):
        to = e.get('to') or ''
        if to and Path(to).is_file() and to not in seen:
            seen.add(to)
            items.append({'kind': 'ordner', 'id': to, 'from': e.get('from', ''), 'name': e.get('name', ''), 'size': e.get('size', 0), 't': e.get('t', 0)})
    for r in roots:
        rp = Path(str(r)) / '_Papierkorb'
        try:
            if not rp.is_dir():
                continue
            for f in rp.rglob('*'):
                if f.is_file() and f.suffix.lower() in VIDEXT and str(f) not in seen:
                    seen.add(str(f))
                    st = f.stat()
                    items.append({'kind': 'ordner', 'id': str(f), 'from': str(Path(str(r)) / f.relative_to(rp)), 'name': f.name, 'size': st.st_size, 't': int(st.st_mtime)})
        except OSError:
            pass
    if with_win:
        rl = [str(r).lower().rstrip('\\/') for r in roots if r]
        logged = {str(e.get('from', '')).lower() for e in del_log_load() if not e.get('to')}
        for x in win_bin_list():
            fp = (x.get('dir', '').rstrip('\\/') + '\\' + x.get('name', '')).lower()
            if fp in logged or any(x.get('dir', '').lower().startswith(r) for r in rl):
                items.append({'kind': 'windows', 'id': x['id'], 'from': x.get('dir', '').rstrip('\\/') + '\\' + x.get('name', ''), 'name': x.get('name', ''),
                              'size': x.get('size', 0), 'date': x.get('date', '')})
    return items


def deleted_restore(items):
    res, win = [], []
    for it in items:
        if it.get('kind') == 'windows':
            win.append(it)
            continue
        src, dst = Path(str(it.get('id', ''))), Path(str(it.get('from', '')))
        try:
            if not src.is_file():
                raise OSError('Datei nicht gefunden')
            dst.parent.mkdir(parents=True, exist_ok=True)
            if dst.exists():
                dst = unique_path(dst.parent, dst.name)
            shutil.move(str(src), str(dst))
            res.append({'id': it.get('id'), 'ok': True, 'path': str(dst)})
            act_log('wiederhergestellt', dst.name, dst, 0, by='Wiederherstellen')
        except Exception as ex:  # noqa: BLE001
            res.append({'id': it.get('id'), 'ok': False, 'error': str(ex)})
    if win:
        try:
            win_bin_restore([w['id'] for w in win])
            for w in win:
                ok = Path(str(w.get('from', ''))).is_file()
                if ok:
                    act_log('wiederhergestellt', Path(str(w.get('from', ''))).name, w.get('from', ''), 0, by='Wiederherstellen (Windows-Papierkorb)')
                res.append({'id': w['id'], 'ok': ok, 'path': w.get('from', ''), **({} if ok else {'error': 'Windows hat die Datei nicht zurückgelegt (Papierkorb manuell öffnen)'})})
        except Exception as ex:  # noqa: BLE001
            res.extend({'id': w['id'], 'ok': False, 'error': str(ex)} for w in win)
    return res


def rename_items(items):
    res = []
    for it in items:
        p = Path(it.get('path', ''))
        new = p.with_name(safe_name(it.get('new', '')))
        try:
            if not p.is_file():
                raise OSError('Datei nicht gefunden')
            if new.exists() and new != p:
                raise OSError('Name gibt es schon')
            p.rename(new)
            res.append({'path': str(p), 'newpath': str(new), 'ok': True})
        except Exception as ex:  # noqa: BLE001
            res.append({'path': str(p), 'ok': False, 'error': str(ex)})
    return res


def tmdb(names, key):
    """names: [{title, year}] -> {"Titel|Jahr": {title, year} oder None} (deutsche Titel von themoviedb.org)."""
    out = {}
    for n in names[:200]:
        k = '%s|%s' % (n.get('title', ''), n.get('year') or '')
        if k not in TMDB_CACHE:
            q = {'api_key': key, 'query': n.get('title', ''), 'language': 'de-DE'}
            if n.get('year'):
                q['year'] = n['year']
            try:
                with urllib.request.urlopen('https://api.themoviedb.org/3/search/movie?' + urllib.parse.urlencode(q), timeout=10) as r:
                    data = json.loads(r.read().decode('utf-8'))
                hit = (data.get('results') or [None])[0]
                TMDB_CACHE[k] = {'title': hit['title'], 'year': (hit.get('release_date') or '')[:4]} if hit else None
            except Exception:  # noqa: BLE001
                TMDB_CACHE[k] = None
        out[k] = TMDB_CACHE[k]
    return out


# ---------- Filmdatenbank (3.0.71) ----------
FDB_FILE = HOME / 'filmdb.json'
FDB_LOCK = threading.Lock()
FDB_NEW = {'t': 0, 'k': '', 'v': None}


def fdb_load():
    try:
        return json.loads(FDB_FILE.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'movies': {}, 'colls': {}, 'have': [], 't': 0}


def fdb_save(db):
    with FDB_LOCK:
        HOME.mkdir(parents=True, exist_ok=True)
        tmp = FDB_FILE.with_suffix('.tmp')
        tmp.write_text(json.dumps(db, ensure_ascii=False), encoding='utf-8')
        tmp.replace(FDB_FILE)


def tmdb_get(path, key, **q):
    q = dict(q, api_key=key)
    req = urllib.request.Request('https://api.themoviedb.org/3' + path + '?' + urllib.parse.urlencode(q),
                                 headers={'User-Agent': 'Butchies-Video-Converter'})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode('utf-8'))


def fdb_norm2(t):
    import unicodedata
    t = unicodedata.normalize('NFD', str(t or '').lower().replace('ß', 'ss').replace('ä', 'ae').replace('ö', 'oe').replace('ü', 'ue'))
    t = ''.join(c for c in t if not unicodedata.combining(c))
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z0-9]+', ' ', t)).strip()


FDB_ROM = {'ii': '2', 'iii': '3', 'iv': '4', 'vi': '6', 'vii': '7', 'viii': '8', 'ix': '9'}
FDB_NUMW = {'zwei': '2', 'two': '2', 'drei': '3', 'three': '3', 'vier': '4', 'four': '4', 'funf': '5', 'five': '5', 'sechs': '6', 'six': '6'}
FDB_NOISE = {'teil', 'part', 'pt', 'kapitel', 'chapter', 'vol', 'volume', 'und', 'and', 'et', 'y'}
FDB_ART = {'die', 'der', 'das', 'the', 'ein', 'eine', 'a', 'an', 'le', 'la', 'les'}


def fdb_tokens(t):
    """Titel -> Wörter ohne Artikel/Füllwörter; römische Zahlen (II, IV …), Zahlwörter (zwei) und „Teil 2“ werden zu Ziffern."""
    words = fdb_norm2(t).split()
    out = []
    for i, w in enumerate(words):
        if w in FDB_ART or w in FDB_NOISE:
            continue
        if w in FDB_ROM:
            w = FDB_ROM[w]
        elif w in ('v', 'x') and i == len(words) - 1 and len(words) > 1:
            w = '5' if w == 'v' else '10'
        elif w in FDB_NUMW:
            w = FDB_NUMW[w]
        out.append(w)
    return out


def fdb_score(a, b, loose=False):
    """Ähnlichkeit zweier Titel 0..1. Fortsetzungen („Teil 2“, „kehrt zurück“, „III“) zählen NICHT als gleich;
    „II“ = „2“ = „Teil 2“. Fehlt nur der Untertitel hinter der Nummer („Hotel Transsilvanien 3“), gilt das als fast gleich (0,9)."""
    import difflib
    ta, tb = fdb_tokens(a), fdb_tokens(b)
    if not ta or not tb:
        return 0.0
    if ta == tb:
        return 1.0
    num = re.compile(r'^\d+$')
    na, nb = sorted(w for w in ta if num.match(w)), sorted(w for w in tb if num.match(w))
    if na != nb:
        # 3.0.96: „Mad Max 3 Beyond Thunderdome“ = „Mad Max Beyond Thunderdome“: Nummer nur auf einer Seite -> nur mit gleichem Jahr (loose)
        if loose and (not na or not nb):
            ta = [w for w in ta if not num.match(w)]
            tb = [w for w in tb if not num.match(w)]
            if not ta or not tb:
                return 0.0
            if ta == tb:
                return 0.9
            return min(difflib.SequenceMatcher(None, ' '.join(ta), ' '.join(tb)).ratio(), 0.89)
        return 0.0
    r = difflib.SequenceMatcher(None, ' '.join(ta), ' '.join(tb)).ratio()
    if set(ta) != set(tb) and (set(ta) < set(tb) or set(tb) < set(ta)):
        sh, lg = (ta, tb) if len(ta) < len(tb) else (tb, ta)
        if lg[:len(sh)] == sh and any(num.match(w) for w in sh):
            return max(min(r, 0.7), 0.9)   # Untertitel weggelassen
        return min(r, 0.7)   # eines ist nur Teilmenge des anderen = andere Fortsetzung
    return r


def fdb_try(fn, *a, **kw):
    """TMDB-Abfrage mit Wiederholung (Zeitüberschreitung, zu viele Abfragen auf einmal). 401 (falscher Schlüssel) sofort weiterreichen."""
    last = None
    for i in range(4):
        try:
            return fn(*a, **kw)
        except Exception as ex:  # noqa: BLE001
            last = ex
            if '401' in str(ex) or '404' in str(ex):
                raise
            time.sleep(1.5 * (i + 1))
    raise last


def fdb_pick(results, title, year):
    """Bester Treffer statt blind der erste: Titel-Ähnlichkeit + Jahr. Zu unähnliche Treffer (unter 0,6) zählen nicht
    (sonst wird ein falscher Film als „vorhanden“ eingetragen und der richtige fehlt)."""
    best, bs = None, -1
    for r in results or []:
        sy = bool(year and (r.get('release_date') or '')[:4] == str(year))
        t = max(fdb_score(title, r.get('title'), sy), fdb_score(title, r.get('original_title'), sy))
        sc = t
        if year and (r.get('release_date') or '')[:4] == str(year):
            sc += 0.25
        if t >= 0.6 and sc > bs:
            best, bs = r, sc
    return best


def task_fdb(tid, items, key, lang):
    """items: [{t: Titel, y: Jahr}] aus den Ordnern -> TMDB: Film, Sammlung, alle Teile. Nichts wird an Dateien geändert."""
    T = TASKS[tid]
    db = fdb_load()
    db.setdefault('movies', {})
    db.setdefault('colls', {})
    have = set()
    src = {}
    items = items[:6000]
    now = time.time()
    fails = 0
    for i, it in enumerate(items):
        if T.get('cancel'):
            raise Abort()
        T['pct'] = round(i / max(1, len(items)) * 90)
        T['phase'] = 'Filme abfragen %d/%d' % (i + 1, len(items))
        k = '%s|%s' % (str(it.get('t', '')).lower(), it.get('y') or '')
        m = db['movies'].get(k)
        if not m or m.get('v') != 4 or now - m.get('at', 0) > 30 * 86400:
            try:
                q = {'query': it.get('t', ''), 'language': lang}
                if it.get('y'):
                    q['year'] = it['y']
                res = fdb_try(tmdb_get, '/search/movie', key, **q).get('results') or []
                hit = fdb_pick(res, it.get('t', ''), it.get('y'))
                if not hit and it.get('y'):   # Jahr weglassen (Dateiname kann falsch sein)
                    q.pop('year', None)
                    res = fdb_try(tmdb_get, '/search/movie', key, **q).get('results') or []
                    hit = fdb_pick(res, it.get('t', ''), it.get('y'))
                if hit:
                    det = fdb_try(tmdb_get, '/movie/%d' % hit['id'], key, language=lang)
                    gen = [g.get('id') for g in det.get('genres') or []]
                    col = det.get('belongs_to_collection')
                    m = {'id': hit['id'], 'title': det.get('title') or hit.get('title'),
                         'year': (det.get('release_date') or '')[:4], 'poster': det.get('poster_path') or '',
                         'v': 4, 'kids': bool(set(gen) & {16, 10751}), 'coll': {'id': col['id'], 'name': col.get('name', '')} if col else None, 'at': now}
                else:
                    m = {'id': 0, 'v': 4, 'at': now}
            except Exception as ex:  # noqa: BLE001
                if '401' in str(ex):
                    raise ValueError('TMDB-Schlüssel wird nicht angenommen')
                fails += 1
                m = None
            if m is not None:
                db['movies'][k] = m
        if m and m.get('id'):
            have.add(m['id'])
            src.setdefault(str(m['id']), it.get('n') or it.get('t', ''))
    cols = {m['coll']['id'] for m in db['movies'].values() if m.get('coll')}
    for j, cid in enumerate(sorted(cols)):
        if T.get('cancel'):
            raise Abort()
        T['pct'] = 90 + round(j / max(1, len(cols)) * 10)
        T['phase'] = 'Sammlungen %d/%d' % (j + 1, len(cols))
        c = db['colls'].get(str(cid))
        if c and c.get('v') == 2 and now - c.get('at', 0) < 7 * 86400:
            continue
        try:
            det = fdb_try(tmdb_get, '/collection/%d' % cid, key, language=lang)
            parts = [{'id': p['id'], 'title': p.get('title', ''), 'year': (p.get('release_date') or '')[:4],
                      'ot': p.get('original_title', ''), 'poster': p.get('poster_path') or '', 'rel': p.get('release_date') or ''} for p in det.get('parts') or []]
            parts.sort(key=lambda p: p['rel'] or '9999')
            db['colls'][str(cid)] = {'name': det.get('name', ''), 'parts': parts, 'at': now, 'v': 2}
        except Exception:  # noqa: BLE001
            fails += 1
    # Zweite Runde: Teile einer Sammlung, die noch fehlen, mit den eigenen Dateinamen vergleichen
    # (deutsche Titel weichen oft von TMDB ab). Nur Ähnlichkeit, nichts wird verändert.
    for c in db['colls'].values():
        for pt in c.get('parts') or []:
            if pt['id'] in have:
                continue
            best, bs = None, 0.0
            full = [pt.get('title', ''), pt.get('ot', '')]
            # Kurzform vor „ - “ / „: “ (z. B. „Alien - Das unheimliche Wesen …“ -> „Alien“) zählt nur bei gleichem Jahr und exakt gleichem Titel
            short = [re.split(r'\s+[-–]\s+|:\s+', t, maxsplit=1)[0] for t in full if t]
            for it in items:
                same_y = bool(it.get('y') and pt.get('year') and str(it['y']) == str(pt['year']))
                sc = max(fdb_score(it.get('t', ''), t, same_y) for t in full if t) if any(full) else 0.0
                if sc < 0.85:   # 3.0.93: nur fast gleiche Titel gelten als „vorhanden“ (Jahr allein darf nichts retten)
                    continue
                if same_y:
                    sc += 0.2
                    if any(fdb_score(it.get('t', ''), t) >= 1.0 for t in short):
                        sc = max(sc, 1.2)
                if sc > bs:
                    best, bs = it, sc
            if best and bs >= 0.93:
                have.add(pt['id'])
                src.setdefault(str(pt['id']), best.get('n') or best.get('t', ''))
    db['have'] = sorted(have)
    db['src'] = src
    db['t'] = int(now)
    fdb_save(db)
    T['result'] = {'ok': True, 'n': len(items), 'colls': len(cols), 'fails': fails}
    T['pct'], T['state'] = 100, 'fertig'


def fdb_new(key, lang, region):
    """Neu im Kino/Heimkino und kommt bald (TMDB, Region), 1 Stunde im Speicher."""
    ck = '%s|%s|%s' % (key[:6], lang, region)
    if FDB_NEW['k'] == ck and time.time() - FDB_NEW['t'] < 3600 and FDB_NEW['v'] is not None:
        return FDB_NEW['v']
    out = {}
    for name, ep in (('now', '/movie/now_playing'), ('soon', '/movie/upcoming')):
        res = tmdb_get(ep, key, language=lang, region=region).get('results') or []
        out[name] = [{'id': r['id'], 'title': r.get('title', ''), 'year': (r.get('release_date') or '')[:4],
                      'rel': r.get('release_date') or '', 'poster': r.get('poster_path') or ''} for r in res[:30]]
    FDB_NEW.update(t=time.time(), k=ck, v=out)
    return out


def fdb_norm(t):
    t = re.sub(r'<[^>]+>', ' ', t or '')
    import html as _h
    t = _h.unescape(t).lower()
    for a, b in (('ä', 'ae'), ('ö', 'oe'), ('ü', 'ue'), ('ß', 'ss')):
        t = t.replace(a, b)
    return re.sub(r'[^a-z0-9]+', '', t)


def fdb_nums(t):
    """Fortsetzungs-Nummern eines Titels (Ziffern 2-19 und römisch II-X), Jahreszahlen zählen nicht."""
    rom = {'ii': '2', 'iii': '3', 'iv': '4', 'v': '5', 'vi': '6', 'vii': '7', 'viii': '8', 'ix': '9', 'x': '10'}
    t = re.sub(r'<[^>]+>', ' ', t or '').lower()
    t = re.sub(r'\(?\b(?:19|20)\d\d\b\)?', ' ', t)
    out = set()
    for w in re.findall(r'[a-z0-9]+', t):
        if w.isdigit() and 1 < int(w) < 20:
            out.add(w)
        elif w in rom:
            out.add(rom[w])
    return out


def fdb_direct(body, base, want, year, title=''):
    """Sucht auf einer Ergebnisseite den Link, dessen Text zum Filmtitel passt (direkter Link zum Film). Nur was im Seitentext steht."""
    from html.parser import HTMLParser
    found = []

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.cur = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == 'a' and a.get('href'):
                self.cur = {'href': a['href'], 'txt': [a.get('title') or '']}
            elif tag == 'img' and self.cur is not None:
                self.cur['txt'].append(a.get('alt') or '')

        def handle_data(self, data):
            if self.cur is not None:
                self.cur['txt'].append(data)

        def handle_endtag(self, tag):
            if tag == 'a' and self.cur is not None:
                found.append(self.cur)
                self.cur = None
    try:
        P().feed(body[:600000])
    except Exception:  # noqa: BLE001
        return None
    best, bs = None, 0
    for a in found:
        href = a['href'].strip()
        if not href or href.startswith(('#', 'javascript:', 'mailto:')):
            continue
        txt = ' '.join(t for t in a['txt'] if t).strip()
        nt = fdb_norm(txt)
        if not nt or want not in nt or len(nt) > len(want) + 60:
            continue
        if title and fdb_nums(txt) != fdb_nums(title):
            continue  # andere Fortsetzung (z. B. Teil 1 statt 2) -> kein Treffer
        sc = 10 - min(9, (len(nt) - len(want)) / max(1, len(want)) * 3)
        if nt == want:
            sc += 10
        if year and year in txt:
            sc += 6
        if sc > bs:
            u = urllib.parse.urljoin(base, href)
            if u.lower().startswith(('http://', 'https://')) and u.split('#')[0] != base.split('#')[0]:
                best, bs = (u, txt[:80]), sc
    return best


def fdb_get(u, limit=600000):
    """Seite laden -> (Endadresse, Text, Status). Nur http/https."""
    if not re.match(r'^https?://', u, re.I):
        raise ValueError('Nur http/https-Adressen')
    req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Butchies-Video-Converter)', 'Accept-Language': 'de'})
    with urllib.request.urlopen(req, timeout=10) as resp:
        body = resp.read(limit).decode(resp.headers.get_content_charset() or 'utf-8', 'replace')
        return resp.geturl(), body, resp.status


def fdb_probe(url, sample='Matrix'):
    """Einrichtung: Startseite lesen, Suchfeld finden, Such-Adresse vorschlagen (mit Probe-Suche). Nichts wird gespeichert."""
    from html.parser import HTMLParser
    url = (url or '').strip()
    if not re.match(r'^https?://', url, re.I):
        try:
            final, body, _ = fdb_get('https://' + url)
        except Exception:  # noqa: BLE001
            final, body, _ = fdb_get('http://' + url)
    else:
        final, body, _ = fdb_get(url)
    host = urllib.parse.urlparse(final).netloc
    name = ''
    m = re.search(r'property=["\']og:site_name["\'][^>]*content=["\']([^"\']+)', body, re.I) or re.search(r'<title[^>]*>([^<]+)', body, re.I)
    if m:
        import html as _h
        name = re.split(r'\s[|\-–—]\s', _h.unescape(m.group(1)).strip())[0][:40]
    forms = []

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.f = None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == 'form':
                self.f = {'action': a.get('action') or '', 'method': (a.get('method') or 'get').lower(), 'in': []}
            elif tag == 'input' and self.f is not None:
                self.f['in'].append(a)

        def handle_endtag(self, tag):
            if tag == 'form' and self.f is not None:
                forms.append(self.f)
                self.f = None
    try:
        P().feed(body)
    except Exception:  # noqa: BLE001
        pass
    cands, seen = [], set()

    def add(tpl, how, note=''):
        if tpl not in seen and len(cands) < 6:
            seen.add(tpl)
            cands.append({'url': tpl, 'how': how, 'note': note})
    KEY = ('q', 's', 'query', 'search', 'keyword', 'keywords', 'k', 'term', 'searchterm', 'suche', 'text', 'find')
    for f in forms:
        field = None
        for i in f['in']:
            nm = (i.get('name') or '').lower()
            ty = (i.get('type') or 'text').lower()
            hint = ((i.get('placeholder') or '') + (i.get('aria-label') or '') + (i.get('id') or '')).lower()
            if nm and ty in ('search', 'text') and (ty == 'search' or nm in KEY or 'such' in hint or 'search' in hint):
                field = i
                break
        if not field:
            continue
        parts = []
        for i in f['in']:
            nm = i.get('name')
            ty = (i.get('type') or 'text').lower()
            if not nm:
                continue
            if i is field:
                parts.append(urllib.parse.quote(nm) + '={titel}')
            elif ty == 'hidden':
                parts.append(urllib.parse.quote(nm) + '=' + urllib.parse.quote(i.get('value') or ''))
        act = urllib.parse.urljoin(final, f['action'] or '')
        if f['method'] == 'post':
            add(act, 'Suchformular', 'Das Formular sendet per POST – das kann das Programm nicht.')
            cands[-1]['bad'] = True
            continue
        add(act.split('?')[0] + '?' + '&'.join(parts), 'Suchformular')
    mo = re.search(r'<link[^>]+opensearchdescription[^>]*href=["\']([^"\']+)', body, re.I)
    if mo:
        try:
            _, x, _ = fdb_get(urllib.parse.urljoin(final, mo.group(1)), 100000)
            for t in re.findall(r'<Url[^>]*template=["\']([^"\']+)["\'][^>]*>', x, re.I):
                if 'searchTerms' in t:
                    t = re.sub(r'\{[^}]*\?\}', '', t).replace('{searchTerms}', '{titel}').replace('&amp;', '&')
                    add(t, 'OpenSearch')
                    break
        except Exception:  # noqa: BLE001
            pass
    base = '%s://%s' % (urllib.parse.urlparse(final).scheme, host)
    if not any(not c.get('bad') for c in cands):
        for g in ('/?s={titel}', '/search?q={titel}', '/suche?q={titel}', '/search/{titel}', '/?q={titel}'):
            add(base + g, 'geraten', 'Gängige Adresse, nicht aus der Seite gelesen.')
    home = fdb_norm(body)[:2000]
    out = []
    for c in cands:
        if c.get('bad'):
            out.append(c)
            continue
        r = fdb_sites(sample, '', [{'name': name or host, 'url': c['url']}], True)
        t = r[0] if r else {}
        c['found'], c['direct'], c['dtext'], c['test'] = t.get('found'), t.get('direct'), t.get('dtext'), t.get('url')
        if c['how'] == 'geraten':
            try:   # geratene Adresse nur behalten, wenn sie wirklich eine andere Seite liefert
                _, b2, st = fdb_get(t['url'])
                if fdb_norm(b2)[:2000] == home:
                    continue
            except Exception:  # noqa: BLE001
                continue
        out.append(c)
    js = len(re.findall(r'<a\s', body, re.I)) < 5
    return {'name': name or host, 'home': final, 'cands': out, 'js': js and not out}


def fdb_sites(title, year, sites, check):
    """Eigene Seiten: Suchadresse aus Vorlage ({titel}, {jahr}); optional prüfen, ob der Titel auf der Seite steht."""
    res = []
    want = fdb_norm(title)
    for s in (sites or [])[:20]:
        url = str(s.get('url') or '')
        if not re.match(r'^https?://', url, re.I):
            continue
        u = url.replace('{titel}', urllib.parse.quote_plus(title)).replace('{jahr}', str(year or ''))
        r = {'name': str(s.get('name') or u)[:60], 'url': u, 'found': None}
        if check and want:
            try:
                req = urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0 (Butchies-Video-Converter)'})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    body = resp.read(600000).decode(resp.headers.get_content_charset() or 'utf-8', 'replace')
                r['found'] = want in fdb_norm(body)
                if s.get('direct') is not False:
                    d = fdb_direct(body, resp.geturl(), want, str(year or ''), title)
                    if d:
                        r['direct'], r['dtext'] = d
                        r['found'] = True
            except Exception:  # noqa: BLE001
                r['found'] = None
        res.append(r)
    return res


def notify(topic, msg):
    topic = re.sub(r'[^\w-]', '', topic or '')
    if not topic:
        raise ValueError('Kein Thema angegeben')
    req = urllib.request.Request('https://ntfy.sh/' + topic, data=msg.encode('utf-8'), method='POST',
                                 headers={'Title': APP_NAME, 'Tags': 'clapper'})
    with urllib.request.urlopen(req, timeout=10):
        pass


def power(action):
    if POWER['timer']:
        POWER['timer'].cancel()
        POWER['timer'] = None
    if os.name != 'nt':
        return
    def release():
        """Wach-halten aufheben, sonst blockiert Windows Ruhezustand/Herunterfahren bzw. fragt nach."""
        try:
            power_request(False)
            import ctypes
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        except Exception:  # noqa: BLE001
            pass

    def do_off():
        release()
        # /f = Programme ohne Rückfrage schließen (sonst kommt das Windows-Fenster „Schließen“), /t 0 = sofort
        subprocess.Popen(['shutdown', '/s', '/f', '/t', '0'], creationflags=NO_WINDOW)
        if CLOSE_APP[0]:
            threading.Timer(1, CLOSE_APP[0]).start()

    def do_sleep():
        release()
        try:
            import ctypes
            ctypes.windll.powrprof.SetSuspendState(False, True, False)    # Energiesparen (nicht Ruhezustand), ohne Rückfrage
        except Exception:  # noqa: BLE001
            subprocess.Popen(['rundll32.exe', 'powrprof.dll,SetSuspendState', '0,1,0'], creationflags=NO_WINDOW)
    if action in ('off', 'sleep'):
        # 60 s Wartezeit im Programm selbst (abbrechbar), dann ohne Windows-Rückfrage ausführen
        POWER['timer'] = threading.Timer(60, do_off if action == 'off' else do_sleep)
        POWER['timer'].daemon = True
        POWER['timer'].start()
    elif action == 'cancel':
        subprocess.Popen(['shutdown', '/a'], creationflags=NO_WINDOW)


def snd_args(e, aidx, snd):
    """Player: Ton-Aufbereiter live (Vorher/Nachher-Vergleich). snd = 'stimme,lautstärke,nacht' z. B. 'light,tv,0'."""
    if not snd:
        return []
    parts = (str(snd).split(',') + ['off', 'off', '0'])[:3]
    voice = parts[0] if parts[0] in SND_VOICE else 'off'
    loud = parts[1] if parts[1] in SND_LOUD else 'off'
    aud = (e.get('tracks') or {}).get('audio') or []
    ch = aud[aidx]['ch'] if 0 <= aidx < len(aud) else '2.0'
    return ['-af', snd_filter(ch, voice, loud, parts[2] == '1')]


def stream_cmd(e, t, aidx, snd=None):
    enc = next((x for x in ('h264_nvenc', 'h264_qsv', 'h264_amf') if HW.get(x)), 'libx264')
    vf = []
    if e.get('hdr') and FILTERS['zscale']:
        vf.append(TONEMAP)
    vf.append("scale='min(1920,iw)':-2")
    if not e.get('hdr'):
        vf.append('format=yuv420p')
    q = {'libx264': ['-preset', 'veryfast', '-crf', '21'], 'h264_nvenc': ['-preset', 'p3', '-cq', '22'],
         'h264_qsv': ['-preset', 'veryfast', '-global_quality', '22'], 'h264_amf': ['-quality', 'speed', '-rc', 'cqp', '-qp_i', '22', '-qp_p', '24']}[enc]
    return [FFMPEG, '-hide_banner', '-v', 'error', '-ss', '%.3f' % t, '-i', e['path'], '-map', '0:v:0', '-map', '0:a:%d?' % aidx,
            '-vf', ','.join(vf), '-c:v', enc] + q + ['-g', '50'] + snd_args(e, aidx, snd) + ['-c:a', 'aac', '-ac', '2', '-b:a', '192k',
                                                   '-f', 'mp4', '-movflags', 'frag_keyframe+empty_moov+default_base_moof', 'pipe:1']


# ---------- Webserver ----------
def temp_items():
    """Temporäre Dateien: alte Arbeitsordner, Update-Downloads, Zwischenspeicher (nie Filme/Listen/Protokolle)."""
    tmp = Path(tempfile.gettempdir())
    now = time.time()
    old, upd, cache = [], [], []
    try:
        for d in tmp.glob('butchies-converter-*'):
            try:
                if d.resolve() == STAGE.resolve() or now - d.stat().st_mtime < 600:
                    continue
            except OSError:
                continue
            old.append(d)
        for d in tmp.glob('bvc-upd*'):
            upd.append(d)
        for d in tmp.glob('Butchies_Video_Converter-Setup*.exe'):
            upd.append(d)
        for d in list(tmp.glob('bvc-del-*')) + list(tmp.glob('bvc-undel-*')):
            cache.append(d)
    except OSError:
        pass
    for nm in ('scancache', 'probecache.json', 'fmtcache.json', 'cmpq.json'):
        q = HOME / nm
        if q.exists():
            cache.append(q)
    return {'old': old, 'upd': upd, 'cache': cache}


def _psize(p):
    try:
        if p.is_file():
            return p.stat().st_size
        return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    except OSError:
        return 0


def temp_size():
    it = temp_items()
    return {k: sum(_psize(x) for x in v) for k, v in it.items()}


def temp_clean():
    freed = 0
    for v in temp_items().values():
        for x in v:
            freed += _psize(x)
            try:
                if x.is_dir():
                    shutil.rmtree(x, ignore_errors=True)
                else:
                    x.unlink()
            except OSError:
                pass
    return {'freed': freed, **temp_size()}


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.0'

    def log_message(self, *a):
        pass

    def send_json(self, code, data):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def local_only(self):
        host = (self.headers.get('Host') or '').split(':')[0]
        origin = self.headers.get('Origin')
        if host not in ('127.0.0.1', 'localhost') or (origin and urllib.parse.urlsplit(origin).hostname not in ('127.0.0.1', 'localhost')):
            self.send_json(403, {'error': 'Nicht erlaubt'})
            return False
        if self.command == 'POST' and self.headers.get('X-Studio') != TOKEN:
            self.send_json(403, {'error': 'Nicht erlaubt'})
            return False
        return True

    def body_json(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n).decode('utf-8') or '{}') if n else {}

    def send_file(self, path, ctype=None):
        path = Path(path)
        size = path.stat().st_size
        ctype = ctype or mimetypes.guess_type(path.name)[0] or 'application/octet-stream'
        start, end = 0, size - 1
        m = re.match(r'bytes=(\d*)-(\d*)', self.headers.get('Range') or '')
        if m and size:
            if m.group(1):
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
            else:
                start = max(size - int(m.group(2) or 0), 0)
            end = min(end, size - 1)
            if start > end:
                self.send_response(416)
                self.send_header('Content-Range', 'bytes */%d' % size)
                self.end_headers()
                return
            self.send_response(206)
            self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
        else:
            self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(end - start + 1 if size else 0))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        with open(path, 'rb') as f:
            f.seek(start)
            left = end - start + 1 if size else 0
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    return
                left -= len(chunk)

    def send_stream(self, cmd, client):
        old = STREAMS.pop(client, None)
        if old:
            try:
                old.kill()
            except Exception:  # noqa: BLE001
                pass
        p = popen(cmd)
        STREAMS[client] = p
        threading.Thread(target=p.stderr.read, daemon=True).start()
        self.send_response(200)
        self.send_header('Content-Type', 'video/mp4')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        try:
            while True:
                chunk = p.stdout.read(1 << 16)
                if not chunk:
                    break
                self.wfile.write(chunk)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
            pass
        finally:
            try:
                p.kill()
            except Exception:  # noqa: BLE001
                pass
            if STREAMS.get(client) is p:
                STREAMS.pop(client, None)

    def do_GET(self):
        if not self.local_only():
            return
        u = urllib.parse.urlsplit(self.path)
        path, q = u.path, {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        LAST_PING[0] = time.time()
        try:
            if path in ('/', '/index.html'):
                # gespeicherte Einstellungen (Design, Auto/Manuell, Vorlagen) gleich mitgeben – vor dem ersten Zeichnen
                html = (UI / 'index.html').read_text(encoding='utf-8')
                conf = json.dumps({'ls': load_config().get('ls') or {}}, ensure_ascii=False).replace('</', '<\\/')
                # 2.17.15: Design schon im <body> setzen – sonst blitzt beim Start ~1 s das Standard-Design auf
                th = str((load_config().get('ls') or {}).get('bvc-theme') or 'lightblue')
                SKIN = {'neon': 'club', 'ocean': 'wellen', 'sunset': 'magazin', 'emerald': 'studio', 'gold': 'lounge', 'mono': 'index'}
                if not re.fullmatch(r'[a-z]{2,20}', th):
                    th = 'lightblue'
                sk = 'tag' if th.startswith('light') else SKIN.get(th, 'club')
                html = html.replace('<body data-theme="neon" data-skin="club">', '<body data-theme="%s" data-skin="%s">' % (th, sk), 1)
                body = html.replace('<script>\n(()=>{', '<script>window.BVC_CONF=%s;</script>\n<script>\n(()=>{' % conf, 1).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(body)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(body)
                return None
            if path.startswith('/fonts/'):
                f = (UI / path.lstrip('/')).resolve()
                if UI.resolve() in f.parents and f.is_file():
                    return self.send_file(f)
                return self.send_json(404, {'error': 'Unbekannt'})
            if path == '/favicon.ico':
                self.send_response(204)
                self.end_headers()
                return None
            if path == '/api/ping':
                return self.send_json(200, {'ok': True})
            if path == '/api/cover':            # Cover/Poster-Bild einer Datei (nur Bilder, für „Fehlende Filme“)
                f = Path(str(q.get('path', '')))
                try:
                    if f.suffix.lower() in ('.jpg', '.jpeg', '.png') and f.is_file() and f.stat().st_size < 20_000_000:
                        return self.send_file(f)
                except OSError:
                    pass
                return self.send_json(404, {'error': 'Kein Bild'})
            if path == '/api/info':
                HW_DONE.wait(20)
                conf = load_config()
                return self.send_json(200, {'version': VERSION, 'show': SHOW, 'ffmpeg': bool(FFMPEG and FFPROBE), 'hw': HW, 'filters': FILTERS, 'gpus': GPU, 'workers': WORKERS, 'cores': os.cpu_count() or 4,
                                            'disks': disks(), 'outdir': outdir(), 'config': conf, 'native': NATIVE[0],
                                            'minibw': mini_bw(), 'minibatch': mini_opt('mini_batch'), 'miniram': bool(load_config().get('mini_ram', False)), 'minihold': mini_opt('mini_hold'), 'mini': {'conf': mini_conf(), 'ok': MINI['ok'], 'info': MINI['info'], 'err': MINI['err']}, 'groups': GROUPS, 'grptag': GROUP_TAG, 'outdir_default': str(default_outdir()), 'beside': bool(conf.get('beside')), 'setup': conf.get('setup')})
            if path == '/api/stats':
                return self.send_json(200, {'stats': stats_load(), 'bench': load_config().get('bench'), 'plan': plan_conf()})
            if path == '/api/jobs':
                return self.send_json(200, {'jobs': [job_view(JOBS[j]) for j in QUEUE if j in JOBS], 'net': NET, 'batch': {k: v for k, v in BATCH.items()}})
            m = re.fullmatch(r'/api/task/([0-9a-f]+)', path)
            if m:
                t = TASKS.get(m.group(1))
                return self.send_json(200 if t else 404, t or {'error': 'Unbekannt'})
            m = re.fullmatch(r'/api/img/([0-9a-f]+)', path)
            if m and m.group(1) in IMGS and Path(IMGS[m.group(1)]).is_file():
                return self.send_file(IMGS[m.group(1)], 'image/jpeg')
            if path == '/api/frame':
                e = fpath(q.get('id', ''))
                w = max(64, min(3840, int(fnum(q.get('w'), 1920))))
                w = min(w, (e.get('w') or w)) // 2 * 2
                out = STAGE / ('fr-%s-%d-%d.jpg' % (e['id'], int(fnum(q.get('t')) * 10), w))
                if out.is_file() or grab(e['path'], fnum(q.get('t')), out, frame_vf(e, w)):
                    return self.send_file(out, 'image/jpeg')
                return self.send_json(500, {'error': 'Standbild nicht möglich'})
            if path == '/api/file':
                e = fpath(q.get('id', ''))
                return self.send_file(e['path'], 'video/mp4' if Path(e['path']).suffix.lower() in ('.mp4', '.m4v', '.mov') else None)
            if path == '/api/stream':
                e = fpath(q.get('id', ''))
                return self.send_stream(stream_cmd(e, fnum(q.get('t')), int(fnum(q.get('a'))), q.get('snd')), q.get('c', 'x'))
            return self.send_json(404, {'error': 'Unbekannt'})
        except ValueError as ex:
            return self.send_json(400, {'error': str(ex)})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            return None
        except Exception as ex:  # noqa: BLE001
            return self.send_json(500, {'error': 'Interner Fehler: %s' % ex})

    def do_POST(self):
        if not self.local_only():
            return
        path = urllib.parse.urlsplit(self.path).path
        LAST_PING[0] = time.time()
        try:
            d = self.body_json()
            if path == '/api/pick':
                return self.send_json(200, {'paths': pick(d.get('kind', 'files'), d.get('start', ''))})
            if path == '/api/add' and d.get('task'):
                return self.send_json(200, {'task': start_task(task_add, [p for p in d.get('paths', []) if p])})
            if path == '/api/add':
                fl = add_files([p for p in d.get('paths', []) if p])
                return self.send_json(200, {'files': fl, 'ignored': LAST_IGN['n']})
            if path == '/api/temp':
                return self.send_json(200, temp_clean() if d.get('clean') else temp_size())
            if path == '/api/own':             # eigene Ergebnisse: Quellen + Namen (Format-Scan erkennt Fertiges sicher)
                d0 = own_load()
                return self.send_json(200, {'src': [str(x.get('src', '')).lower().replace('/', '\\') for x in d0 if x.get('src')],
                                            'names': [str(x.get('n', '')).lower() for x in d0]})
            if path == '/api/fmt':
                return self.send_json(200, {'task': start_task(task_fmt, [str(p) for p in d.get('paths', []) if p])})
            if path == '/api/exists':
                folder = Path(str(d.get('outdir') or '') or outdir())
                dirs = d.get('dirs') or []
                return self.send_json(200, {'exists': [((Path(str(dirs[i])) if i < len(dirs) and dirs[i] else folder) / safe_name(Path(str(n)).name)).is_file() for i, n in enumerate(d.get('names') or [])]})
            if path == '/api/convert':
                jobs = [new_job(it) for it in d.get('items', [])]
                return self.send_json(200, {'jobs': [job_view(j) for j in jobs]})
            if path == '/api/mini':
                act = d.get('action')
                if act == 'save':
                    c = dict(load_config().get('mini') or {})
                    for k in ('on', 'host', 'user', 'port', 'map', 'every', 'dev', 'setup'):
                        if k in d:
                            c[k] = d[k]
                    update_config(mini=c)
                    return self.send_json(200, {'ok': True, 'conf': mini_conf()})
                if act == 'key':
                    return self.send_json(200, {'ok': True, 'pub': mini_keygen()})
                if act == 'probe':
                    m = mini_probe()
                    return self.send_json(200, {'ok': m['ok'], 'info': m['info'], 'error': m['err']})
                if act == 'resolve':
                    import socket
                    try:
                        ip = socket.gethostbyname(str(d.get('name') or '').strip())
                    except Exception:  # noqa: BLE001
                        ip = ''
                    return self.send_json(200, {'ok': bool(ip), 'ip': ip})
                if act == 'stats':
                    return self.send_json(200, {'ok': MINI['ok'], 'stats': mini_stats()})
                if act == 'nas':
                    return self.send_json(200, nas_stats())
                if act == 'opt' and d.get('k') in ('mini_batch', 'mini_hold', 'mini_ram'):
                    update_config(**{d['k']: bool(d.get('v'))})
                    QEVENT.set()
                    return self.send_json(200, {'ok': True})
                if act == 'bw':
                    update_config(mini_bw=max(0, int(fnum(d.get('v'), 100))))
                    return self.send_json(200, {'ok': True, 'bw': mini_bw()})
                if act == 'autosetup':
                    return self.send_json(200, mini_autosetup(str(d.get('sudo') or ''), str(d.get('nasuser') or '').strip(), str(d.get('naspass') or ''), bool(d.get('va', True))))
                if act == 'mounts':
                    return self.send_json(200, {'ok': True, 'mounts': mini_mounts_check(), 'user': mini_conf().get('user') or ''})
                if act == 'nassetup':
                    try:
                        return self.send_json(200, nas_setup_open())
                    except Exception as e:
                        return self.send_json(200, {'ok': False, 'error': str(e)})
                if act == 'naskey':
                    mini_keygen()
                    cmd, c = nas_setup_cmd()
                    return self.send_json(200, {'ok': True, 'cmd': cmd, 'host': c['host'], 'user': c['user']})
                return self.send_json(400, {'ok': False, 'error': 'Unbekannte Aktion'})
            if path == '/api/cancel':
                for jid in d.get('ids') or list(JOBS):
                    cancel_job(jid)
                return self.send_json(200, {'ok': True})
            if path == '/api/pause':
                for j in JOBS.values():
                    if d.get('slot') and j.get('slot') != d.get('slot'):
                        continue
                    if d.get('notslot') and j.get('slot') == d.get('notslot'):
                        continue
                    if j['state'] in ('läuft',) and j.get('proc'):
                        if j.get('slot') == 'mini':
                            mini_signal(j, 'STOP' if d.get('on') else 'CONT')
                        else:
                            suspend(j['proc'], bool(d.get('on')))
                        j['paused'] = bool(d.get('on'))
                return self.send_json(200, {'ok': True})
            if path == '/api/clear':
                with QLOCK:
                    for jid in [x for x in QUEUE if JOBS[x]['state'] in ('fertig', 'fehler', 'abgebrochen')]:
                        QUEUE.remove(jid)
                        JOBS.pop(jid, None)
                return self.send_json(200, {'ok': True})
            if path == '/api/vmaf':
                e = fpath(d.get('id', ''))
                fr = [f for f in d.get('fracs', [.25, .5, .75]) if 0 <= fnum(f) <= 1][:5] or [.5]
                return self.send_json(200, {'task': start_task(task_vmaf, e, list(d.get('vargs') or []), fr, int(fnum(d.get('seg'), 8)))})
            if path == '/api/qsearch':
                e = fpath(d.get('id', ''))
                tg = max(70.0, min(99.0, fnum(d.get('target'), 90)))
                return self.send_json(200, {'task': start_task(task_qsearch, e, list(d.get('vargs') or []), tg, int(fnum(d.get('start'), 23)),
                                                               d.get('slot') if d.get('slot') in ('cpu', 'gpu1', 'gpu2') else 'cpu')})
            if path == '/api/grp-scan':
                ex = [str(x) for x in (d.get('extra') or [])][:2000]
                return self.send_json(200, {'task': start_task(task_grpscan, str(d.get('dir', '')), 'remove' if d.get('mode') == 'remove' else 'replace',
                                                               GROUP_TAG, ex)})
            if path == '/api/grp-rename':
                return self.send_json(200, grp_rename(list(d.get('items') or [])))
            if path == '/api/unsuffix':
                return self.send_json(200, unsuffix([str(x) for x in (d.get('dirs') or [])][:10]))
            if path == '/api/grp-undo':
                return self.send_json(200, grp_undo())
            if path == '/api/bench':
                return self.send_json(200, {'task': start_task(task_bench)})
            if path == '/api/stats-reset':
                with STATS_LOCK:
                    STATS_FILE.unlink(missing_ok=True)
                return self.send_json(200, {'ok': True})
            if path == '/api/abshot':
                e = fpath(d.get('id', ''))
                return self.send_json(200, {'task': start_task(task_abshot, e, list(d.get('vargs') or []), fnum(d.get('frac'), .5))})
            if path == '/api/update':
                if busy() and d.get('install'):
                    raise ValueError('Es läuft gerade eine Umwandlung – bitte erst danach aktualisieren')
                if d.get('install'):
                    return self.send_json(200, {'task': start_task(task_update)})
                try:
                    return self.send_json(200, update_check(bool(d.get('force'))))
                except Exception as ex:  # noqa: BLE001
                    return self.send_json(200, {'current': VERSION, 'error': 'GitHub nicht erreichbar (%s)' % ex})
            if path == '/api/syscheck':
                r = syscheck(d.get('client') or {})
                if r['path'] and os.name == 'nt':
                    try:
                        subprocess.Popen(['explorer', '/select,', r['path']])
                    except Exception:  # noqa: BLE001
                        pass
                return self.send_json(200, r)
            if path == '/api/scan':
                rec = d.get('recursive', True) is not False
                if d.get('cached'):
                    try:
                        c = json.loads(scan_cache_file(d.get('path', ''), rec).read_text(encoding='utf-8'))
                        c['space'] = None
                        return self.send_json(200, {'cached': c})
                    except (OSError, ValueError):
                        pass
                if not Path(d.get('path', '')).is_dir():
                    raise ValueError('Ordner nicht gefunden')
                return self.send_json(200, {'task': start_task(task_scan, d.get('path', ''), d.get('recursive', True) is not False)})
            if path == '/api/status':
                STATUS.update(title=str(d.get('title') or '')[:120], pct=d.get('pct'), state=str(d.get('state') or 'none'))
                return self.send_json(200, {'ok': True})
            if path == '/api/task-cancel':
                t = TASKS.get(str(d.get('id', '')))
                if t:
                    t['cancel'] = True
                return self.send_json(200, {'ok': bool(t)})
            if path == '/api/space':
                seen, out = set(), []
                for p in (d.get('paths') or [])[:20]:
                    if p and p not in seen and Path(p).exists():
                        seen.add(p)
                        out.append(space(p))
                return self.send_json(200, {'space': out})
            if path == '/api/hashtask':
                return self.send_json(200, {'task': start_task(task_hash, [p for p in d.get('paths', [])][:2000])})
            if path == '/api/hash':
                out = {}
                for p in d.get('paths', [])[:2000]:
                    try:
                        out[p] = quick_hash(p)
                    except OSError:
                        out[p] = None
                return self.send_json(200, {'hashes': out})
            if path == '/api/cmpq':
                prs = [[str(x[0]), str(x[1])] for x in (d.get('pairs') or []) if isinstance(x, list) and len(x) == 2][:5000]
                if d.get('cached'):
                    return self.send_json(200, {'res': cmpq_cached(prs)})
                return self.send_json(200, {'task': start_task(task_cmpq, prs, bool(d.get('deep')))})
            if path == '/api/fp':
                return self.send_json(200, {'task': start_task(task_fp, [p for p in d.get('paths', [])][:500])})
            if path == '/api/verify':          # neue Datei vorhanden? (vor dem Löschen des Originals)
                return self.send_json(200, {'results': [verify_pair(it) for it in (d.get('items') or [])]})
            if path == '/api/delete':
                return self.send_json(200, {'results': delete_items(d.get('items', []))})
            if path == '/api/deleted':          # Gelöschtes anzeigen / zurückholen
                if d.get('restore'):
                    return self.send_json(200, {'results': deleted_restore(d.get('items') or [])})
                return self.send_json(200, {'items': deleted_list([str(x) for x in (d.get('roots') or []) if x], bool(d.get('win', True)))})
            if path == '/api/restore':
                res = []
                for mv in d.get('moves', []):
                    try:
                        Path(mv['from']).parent.mkdir(parents=True, exist_ok=True)
                        shutil.move(mv['to'], mv['from'])
                        res.append({'ok': True, 'path': mv['from']})
                        act_log('wiederhergestellt', Path(mv['from']).name, mv['from'], 0, by='Rückgängig')
                    except Exception as ex:  # noqa: BLE001
                        res.append({'ok': False, 'path': mv.get('from'), 'error': str(ex)})
                return self.send_json(200, {'results': res})
            if path == '/api/snap':
                src = Path(str(d.get('path') or ''))
                if not src.is_file():
                    raise ValueError('Datei nicht gefunden')
                info = probe(str(src)) or {}
                dur = fnum(info.get('dur')) or 600
                out = src.with_suffix('.jpg')
                if out.exists() and not d.get('over'):
                    out = src.with_name(src.stem + '-bild.jpg')
                ok = grab(str(src), dur * fnum(d.get('at') or 0.18), out, 'scale=1920:-2', timeout=90)
                return self.send_json(200 if ok else 500, {'ok': ok, 'path': str(out), 'error': '' if ok else 'Standbild nicht möglich'})
            if path == '/api/rename':
                return self.send_json(200, {'results': rename_items(d.get('items', []))})
            if path == '/api/tmdb':
                key = d.get('key') or load_config().get('tmdb', '')
                if not key:
                    raise ValueError('Kein TMDB-Schlüssel eingetragen')
                return self.send_json(200, {'titles': tmdb(d.get('names', []), key)})
            if path == '/api/fdb':
                key = d.get('key') or load_config().get('tmdb', '')
                lang = d.get('lang') or 'de-DE'
                if d.get('read'):
                    return self.send_json(200, {'db': fdb_load()})
                if d.get('clear'):
                    try:
                        FDB_FILE.unlink()
                    except OSError:
                        pass
                    FDB_NEW['v'] = None
                    return self.send_json(200, {'ok': True})
                if d.get('probe'):
                    return self.send_json(200, {'probe': fdb_probe(str(d['probe']), str(d.get('sample') or 'Matrix'))})
                if d.get('sites') is not None and d.get('title'):
                    return self.send_json(200, {'sites': fdb_sites(str(d['title']), d.get('year'), d['sites'], bool(d.get('check')))})
                if not key:
                    raise ValueError('Kein TMDB-Schlüssel eingetragen')
                if d.get('test'):
                    tmdb_get('/configuration', key)
                    return self.send_json(200, {'ok': True})
                if d.get('new'):
                    return self.send_json(200, {'new': fdb_new(key, lang, d.get('region') or 'DE')})
                return self.send_json(200, {'task': start_task(task_fdb, (d.get('items') or []), key, lang)})
            if path == '/api/notify':
                notify(d.get('topic', ''), d.get('msg', 'Fertig'))
                return self.send_json(200, {'ok': True})
            if path == '/api/power':
                power(d.get('action', 'cancel'))
                return self.send_json(200, {'ok': True})
            if path == '/api/config':
                update_config(**{k: d[k] for k in ('outdir', 'theme', 'intro', 'tmdb', 'ntfy', 'auto', 'presets', 'ls', 'lsset', 'lsdel', 'monoff', 'load', 'plan', 'beside') if k in d})
                return self.send_json(200, {'ok': True, 'outdir': outdir()})
            if path == '/api/actlog':           # Film-Protokoll lesen bzw. im Explorer zeigen
                if d.get('show'):
                    ACT_LOG.parent.mkdir(parents=True, exist_ok=True)
                    if not ACT_LOG.exists():
                        ACT_LOG.write_text('', encoding='utf-8')
                    show_in_folder(str(ACT_LOG))
                    return self.send_json(200, {'ok': True})
                its = act_read(int(d.get('limit') or 3000) if not d.get('sd') else 200000)
                if d.get('sd'):                 # nur Filme mit neu gemachtem Ton/Bild (Datenbank „Ton neu“)
                    its = [x for x in its if x.get('sd')]
                return self.send_json(200, {'items': its, 'path': str(ACT_LOG)})
            if path == '/api/errlog':          # Fehler-Protokoll lesen bzw. im Explorer zeigen
                if d.get('show'):
                    ERR_LOG.parent.mkdir(parents=True, exist_ok=True)
                    if not ERR_LOG.exists():
                        ERR_LOG.write_text('', encoding='utf-8')
                    show_in_folder(str(ERR_LOG))
                    return self.send_json(200, {'ok': True})
                try:
                    t = ERR_LOG.read_text(encoding='utf-8', errors='replace')[-20000:]
                except OSError:
                    t = ''
                return self.send_json(200, {'text': t, 'path': str(ERR_LOG)})
            if path == '/api/show':
                target = d.get('path') or outdir()
                Path(target if not Path(target).suffix else Path(target).parent).mkdir(parents=True, exist_ok=True)
                show_in_folder(target)
                return self.send_json(200, {'ok': True})
            if path == '/api/open-url':
                if str(d.get('url', '')).startswith(('https://', 'http://')):
                    webbrowser.open(d['url'])
                return self.send_json(200, {'ok': True})
            if path == '/api/quit':
                stop_all()
                if not NATIVE[0]:
                    threading.Timer(0.6, lambda: os._exit(0)).start()
                return self.send_json(200, {'ok': True})
            return self.send_json(404, {'error': 'Unbekannt'})
        except ValueError as ex:
            return self.send_json(400, {'error': str(ex)})
        except Exception as ex:  # noqa: BLE001
            return self.send_json(500, {'error': 'Interner Fehler: %s' % ex})


def pick(kind, start=''):
    """Datei- bzw. Ordner-Auswahl im Programmfenster."""
    win = WIN[0]
    if not win:
        raise ValueError('Auswahl-Fenster gibt es nur im Programm – bitte Dateien hineinziehen.')
    import webview
    try:
        if kind == 'folder':
            res = win.create_file_dialog(webview.FOLDER_DIALOG, directory=start or '')
        else:
            exts = ';'.join('*' + x for x in sorted(VIDEXT))
            res = win.create_file_dialog(webview.OPEN_DIALOG, directory=start or '', allow_multiple=True,
                                         file_types=('Videos (%s)' % exts, 'Alle Dateien (*.*)'))
    except Exception:  # noqa: BLE001
        return []
    return list(res or [])


# ---------- Programmfenster (wie im ffmpeg_encode Studio) ----------
def open_window(url):
    """Ersatz ohne WebView2: App-Fenster von Edge oder Chrome."""
    candidates = []
    if os.name == 'nt':
        for base in (os.environ.get('PROGRAMFILES(X86)'), os.environ.get('PROGRAMFILES'), os.environ.get('LOCALAPPDATA')):
            if base:
                candidates += [Path(base) / 'Microsoft/Edge/Application/msedge.exe', Path(base) / 'Google/Chrome/Application/chrome.exe']
    else:
        candidates += [Path(p) for p in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/microsoft-edge')]
    for exe in candidates:
        if exe.is_file():
            try:
                return subprocess.Popen([str(exe), '--app=' + url, '--start-maximized', '--user-data-dir=' + str(HOME / 'window'),
                                         '--no-first-run', '--no-default-browser-check'])
            except OSError:
                pass
    webbrowser.open(url)
    return None


STATUS = {'title': '', 'pct': None, 'state': 'none'}     # kommt von der Oberfläche (/api/status)


class Taskbar:
    """Windows-Taskleiste: Fortschrittsbalken im Programm-Symbol (ITaskbarList3, ohne Zusatzpakete)."""
    STATES = {'none': 0, 'busy': 1, 'normal': 2, 'error': 4, 'paused': 8}

    def __init__(self):
        import ctypes
        import uuid
        from ctypes import wintypes
        ole = ctypes.windll.ole32
        ole.CoInitialize(None)

        class GUID(ctypes.Structure):
            _fields_ = [('b', ctypes.c_ubyte * 16)]

        def guid(t):
            g = GUID()
            ctypes.memmove(ctypes.byref(g), uuid.UUID(t).bytes_le, 16)
            return g
        clsid, iid = guid('56FDF344-FD6D-11d0-958A-006097C9A090'), guid('ea1afb91-9e28-4b86-90e9-9e9f8a5eee6f')
        p = ctypes.c_void_p()
        if ole.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(p)) != 0 or not p.value:
            raise OSError('ITaskbarList3 nicht verfügbar')
        vt = ctypes.cast(ctypes.cast(p, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
        self.p = p
        ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(vt[3])(p)                               # HrInit
        self._val = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.HWND, ctypes.c_ulonglong, ctypes.c_ulonglong)(vt[9])
        self._state = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.HWND, ctypes.c_int)(vt[10])

    def show(self, hwnd, state, pct):
        self._state(self.p, hwnd, self.STATES.get(state, 0))
        if pct is not None and state in ('normal', 'paused', 'error'):
            self._val(self.p, hwnd, int(max(0, min(100, pct)) * 10), 1000)


def taskbar_loop(frame):
    """Nur wenn das Programm minimiert ist: Fenstertitel (= Text am Taskleisten-Symbol) zeigt, was gerade passiert,
    und das Symbol bekommt einen Fortschrittsbalken. Wieder geöffnet: normaler Titel, kein Balken."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32
    u.IsIconic.argtypes = [wintypes.HWND]
    u.SetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPCWSTR]
    try:
        tb = Taskbar()
    except Exception:  # noqa: BLE001
        tb = None
    last = None
    while True:
        time.sleep(1)
        try:
            hwnd = frame.handle()
            if not hwnd:
                continue
            mini = bool(u.IsIconic(hwnd))
            st = dict(STATUS)
            show = mini and bool(st['title'])
            key = (show, st['title'], st['pct'], st['state']) if show else (False,)
            if key == last:
                continue
            last = key
            u.SetWindowTextW(hwnd, ('%s – %s' % (st['title'], APP_NAME)) if show else APP_NAME)
            if tb:
                tb.show(hwnd, st['state'] if show else 'none', st['pct'])
        except Exception:  # noqa: BLE001
            time.sleep(2)


class WinFrame:
    """Verschiebt, vergrößert und maximiert das rahmenlose Fenster über die Windows-API (wie im Butchies Uploader)."""

    def __init__(self):
        self.win = None
        self.hwnd = 0
        self.saved = None
        self.full = None
        self.busy = False

    def _user32(self):
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
        u.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
        return ctypes, wintypes, u

    def handle(self):
        if self.hwnd:
            return self.hwnd
        try:
            self.hwnd = int(self.win.native.Handle.ToInt64())
        except Exception:  # noqa: BLE001
            ctypes, wintypes, u = self._user32()
            self.hwnd = u.FindWindowW(None, APP_NAME) or 0
        return self.hwnd

    def _rect(self):
        ctypes, wintypes, u = self._user32()
        r = wintypes.RECT()
        u.GetWindowRect(self.handle(), ctypes.byref(r))
        return [r.left, r.top, r.right - r.left, r.bottom - r.top]

    def _set(self, x, y, w, h):
        ctypes, wintypes, u = self._user32()
        u.SetWindowPos(self.handle(), 0, int(x), int(y), int(w), int(h), 0x0004 | 0x0010)

    def _cursor(self):
        ctypes, wintypes, u = self._user32()
        pt = wintypes.POINT()
        u.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def _button_down(self):
        ctypes, wintypes, u = self._user32()
        vk = 0x02 if u.GetSystemMetrics(23) else 0x01
        return bool(u.GetAsyncKeyState(vk) & 0x8000)

    def _work_area(self, full=False):
        ctypes, wintypes, u = self._user32()

        class MONITORINFO(ctypes.Structure):
            _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', wintypes.RECT), ('rcWork', wintypes.RECT), ('dwFlags', wintypes.DWORD)]
        u.MonitorFromWindow.restype = wintypes.HANDLE
        u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MONITORINFO)]
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        u.GetMonitorInfoW(u.MonitorFromWindow(self.handle(), 2), ctypes.byref(mi))
        w = mi.rcMonitor if full else mi.rcWork
        return [w.left, w.top, w.right - w.left, w.bottom - w.top]

    def _scale(self):
        try:
            ctypes, wintypes, u = self._user32()
            return (u.GetDpiForWindow(self.handle()) or 96) / 96
        except Exception:  # noqa: BLE001
            return 1.0

    def _loop(self, fn):
        if self.busy:
            return
        self.busy = True

        def go():
            try:
                for _ in range(20):
                    if self._button_down():
                        break
                    time.sleep(0.01)
                while self._button_down():
                    fn()
                    time.sleep(0.008)
            except Exception:  # noqa: BLE001
                pass
            finally:
                self.busy = False
        threading.Thread(target=go, daemon=True).start()

    def drag(self):
        cx, cy = self._cursor()
        x, y, w, h = self._rect()
        if self.saved:
            rx = (cx - x) / max(w, 1)
            w, h = self.saved[2], self.saved[3]
            x, y = cx - int(w * rx), cy - 20
            self.saved = None
            self._set(x, y, w, h)
        ox, oy = cx - x, cy - y

        def step():
            px, py = self._cursor()
            self._set(px - ox, py - oy, w, h)
        self._loop(step)

    def resize(self, edge):
        if self.saved:
            return
        cx, cy = self._cursor()
        x, y, w, h = self._rect()
        s = self._scale()
        mw, mh = int(960 * s), int(620 * s)

        def step():
            px, py = self._cursor()
            dx, dy = px - cx, py - cy
            nx, ny, nw, nh = x, y, w, h
            if 'r' in edge:
                nw = max(mw, w + dx)
            if 'b' in edge:
                nh = max(mh, h + dy)
            if 'l' in edge:
                nw = max(mw, w - dx)
                nx = x + w - nw
            if 't' in edge:
                nh = max(mh, h - dy)
                ny = y + h - nh
            self._set(nx, ny, nw, nh)
        self._loop(step)

    def toggle_max(self):
        if self.saved:
            self._set(*self.saved)
            self.saved = None
            return False
        self.saved = self._rect()
        self._set(*self._work_area())
        return True

    def is_max(self):
        return bool(self.saved)

    def _monitor(self):
        ctypes, wintypes, u = self._user32()
        u.MonitorFromWindow.restype = wintypes.HANDLE
        u.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
        return u.MonitorFromWindow(self.handle(), 2)

    def monitors(self):
        """Alle Bildschirme als [(links, oben, breite, höhe), …] (ganze Fläche)."""
        ctypes, wintypes, u = self._user32()
        out = []
        proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

        def cb(hmon, hdc, rect, data):
            r = rect.contents
            out.append((r.left, r.top, r.right - r.left, r.bottom - r.top))
            return 1
        u.EnumDisplayMonitors(None, None, proc(cb), 0)
        return sorted(out)

    def _place(self, x, y, w, h):
        ctypes, wintypes, u = self._user32()
        # HWND_TOP (kein „immer im Vordergrund“): Fenster vom 2. Monitor dürfen darüber, Ziehen & Ablegen geht weiter
        u.SetWindowPos(self.handle(), 0, int(x), int(y), int(w), int(h), 0x0010 | 0x0040)

    def toggle_full(self):
        """F11: echtes Vollbild über den ganzen Monitor (ohne Rahmen und Taskleiste), aber NICHT „immer im Vordergrund“ –
        so kann man mit zwei Monitoren weiter Fenster und Dateien hin- und herziehen. Nochmal F11 (oder Esc) = zurück."""
        if self.full:
            rect, mon = self.full
            self.full = None
            if self._monitor() != mon:                      # inzwischen anderer Monitor: dort maximiert
                self.saved = self.saved or rect
                self._place(*self._work_area())
            else:
                self._place(*rect)
            return False
        self.full = (self._rect(), self._monitor())
        self._place(*self._work_area(True))
        return True

    def fit_full(self):
        """Im Vollbild: an den Monitor anpassen, auf dem das Fenster gerade ist (z. B. nach Win+Umschalt+Pfeil)."""
        if self.full and self._rect() != self._work_area(True):
            self._place(*self._work_area(True))
        return bool(self.full)

    def next_monitor(self):
        """Fenster (Vollbild oder maximiert) auf den nächsten Monitor schieben."""
        mons = self.monitors()
        if len(mons) < 2:
            return False
        x, y, w, h = self._rect()
        cx, cy = x + w // 2, y + h // 2
        cur = next((i for i, m in enumerate(mons) if m[0] <= cx < m[0] + m[2] and m[1] <= cy < m[1] + m[3]), 0)
        nx, ny, nw, nh = mons[(cur + 1) % len(mons)]
        # erst grob hinschieben, dann an Monitor bzw. Arbeitsfläche anpassen
        self._place(nx + 40, ny + 40, min(w, nw - 80), min(h, nh - 80))
        if self.full:
            self.full = (self.full[0], self._monitor())
            self._place(*self._work_area(True))
        elif self.saved:
            self._place(*self._work_area())
        return True

    def minimize(self):
        self.win.minimize()

    def _cur_monitor(self):
        mons = self.monitors()
        x, y, w, h = self._rect()
        cx, cy = x + w // 2, y + h // 2
        return next((m for m in mons if m[0] <= cx < m[0] + m[2] and m[1] <= cy < m[1] + m[3]), mons[0] if mons else None)

    def save_state(self):
        """Bildschirm, Vollbild und Maximiert merken – beim nächsten Start geht das Fenster genau so wieder auf."""
        if getattr(self, 'span', None):        # über beide Monitore: der Hauptmonitor ist gemerkt
            return
        try:
            update_config(win={'mon': list(self._cur_monitor() or []), 'full': bool(self.full), 'max': bool(self.saved)})
        except Exception:  # noqa: BLE001
            pass

    def restore_state(self):
        st = load_config().get('win') or {}
        mon = tuple(st.get('mon') or ())
        mons = self.monitors()
        if mon and mon in mons and self._cur_monitor() != mon:
            x, y, w, h = self._rect()
            self._place(mon[0] + 40, mon[1] + 40, min(w, mon[2] - 80), min(h, mon[3] - 80))
            if self.saved:
                self._place(*self._work_area())
        if st.get('full') and not self.full:
            self.toggle_full()

    def close(self):
        self.save_state()
        stop_all()
        for rec in list(POPS.values()):
            rec['bye'] = True
            try:
                rec['win'].destroy()
            except Exception:  # noqa: BLE001
                pass
        try:
            if WIN2[0]:
                WIN2[0].destroy()
        except Exception:  # noqa: BLE001
            pass
        self.win.destroy()


POPS = {}          # ausgelagerte Extra-Fenster (Dialog-ID -> Fenster)
WIN2 = [None]      # zweites Fenster (Monitor 2: Ordner-Abgleich + Player)


def monitor_adapters():
    """Welche Grafikkarte jeden Monitor ansteuert: [(links, oben, breite, höhe, 'AMD Radeon …'), …].
    Hängen die Monitore an verschiedenen Grafikkarten (Laptop: Prozessor-Grafik + eigene Karte), muss Windows
    jedes Bild eines Fensters über beide Monitore von einer Karte zur anderen kopieren – das ruckelt/hängt."""
    out = []
    if os.name != 'nt':
        return out
    import ctypes
    from ctypes import wintypes
    u = ctypes.windll.user32

    class MIX(ctypes.Structure):
        _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', wintypes.RECT), ('rcWork', wintypes.RECT), ('dwFlags', wintypes.DWORD),
                    ('szDevice', wintypes.WCHAR * 32)]

    class DD(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('DeviceName', wintypes.WCHAR * 32), ('DeviceString', wintypes.WCHAR * 128),
                    ('StateFlags', wintypes.DWORD), ('DeviceID', wintypes.WCHAR * 128), ('DeviceKey', wintypes.WCHAR * 128)]
    names = {}
    i = 0
    while True:
        d = DD()
        d.cb = ctypes.sizeof(DD)
        if not u.EnumDisplayDevicesW(None, i, ctypes.byref(d), 0):
            break
        names[d.DeviceName] = d.DeviceString
        i += 1
    u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MIX)]
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, wintypes.HANDLE, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def cb(hmon, hdc, rect, data):
        mi = MIX()
        mi.cbSize = ctypes.sizeof(MIX)
        u.GetMonitorInfoW(hmon, ctypes.byref(mi))
        r = mi.rcMonitor
        out.append((r.left, r.top, r.right - r.left, r.bottom - r.top, names.get(mi.szDevice, '?')))
        return 1
    u.EnumDisplayMonitors(None, None, proc(cb), 0)
    return sorted(out)


def mixed_gpus():
    try:
        return len({a[4] for a in monitor_adapters()}) > 1
    except Exception:  # noqa: BLE001
        return False


def syscheck(client, folder=None):
    """Systemprüfung: alles, was für die Fehlersuche wichtig ist, als Textprotokoll (Desktop)."""
    import platform
    L = []
    add = L.append
    add('=== Butchies Video Converter AI – Systemprotokoll ===')
    add('Erstellt: %s · Version %s (Bau %s)' % (time.strftime('%d.%m.%Y %H:%M:%S'), SHOW, VERSION))
    add('Windows: %s %s (%s)' % (platform.system(), platform.version(), platform.machine()))
    if os.name == 'nt':
        ps = ("$o=[ordered]@{};"
              "$o.cpu=(Get-CimInstance Win32_Processor|Select -First 1).Name;"
              "$o.ram=[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1);"
              "$o.gpus=@(Get-CimInstance Win32_VideoController|%{ $_.Name+' | Treiber '+$_.DriverVersion+' | '+$_.CurrentHorizontalResolution+'x'+$_.CurrentVerticalResolution+' @ '+$_.CurrentRefreshRate+' Hz' });"
              "$k='HKLM:\\SOFTWARE\\WOW6432Node\\Microsoft\\EdgeUpdate\\Clients\\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';"
              "$o.webview2=(Get-ItemProperty $k -EA SilentlyContinue).pv;"
              "$o.os=(Get-CimInstance Win32_OperatingSystem).Caption+' '+(Get-CimInstance Win32_OperatingSystem).BuildNumber;"
              "$o|ConvertTo-Json -Compress")
        try:
            r = run(['powershell', '-NoProfile', '-Command', ps], timeout=40)
            info = json.loads(r.stdout.decode('utf-8', 'replace').strip() or '{}')
            add('System: %s' % info.get('os'))
            add('Prozessor: %s · Arbeitsspeicher: %s GB' % (info.get('cpu'), info.get('ram')))
            add('WebView2: %s' % info.get('webview2'))
            g = info.get('gpus') or []
            for x in (g if isinstance(g, list) else [g]):
                add('Grafikkarte: %s' % x)
        except Exception as ex:  # noqa: BLE001
            add('System-Abfrage fehlgeschlagen: %s' % ex)
    add('')
    add('--- Monitore (Position, Größe, angeschlossen an) ---')
    try:
        for m in monitor_adapters():
            add('  %s,%s  %sx%s  →  %s' % m)
        add('Monitore an verschiedenen Grafikkarten: %s' % ('JA' if mixed_gpus() else 'nein'))
    except Exception as ex:  # noqa: BLE001
        add('  Fehler: %s' % ex)
    add('Oberfläche ohne Grafikkarte gezeichnet: %s · fest auf Prozessor-Grafik: %s · Modus: %s' % ('ja' if SOFT[0] else 'nein', 'ja' if IGPU_UI[0] else 'nein', load_config().get('dualgpu') or 'igpu'))
    add('WebView2-Programm: %s' % '; '.join(webview_exes()))
    add('WebView2-Zusatz: %s' % os.environ.get('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS', '-'))
    c = load_config()
    add('2 Monitore eingeschaltet: %s · Richtung: %s' % (bool(c.get('dual')), c.get('dualdir') or 'auto'))
    add('')
    add('--- Encoder / Arbeiter ---')
    add('FFmpeg: %s' % FFMPEG)
    add('Encoder: %s' % ', '.join(k for k, v in HW.items() if v))
    try:
        add('Erkannte Grafik: %s' % '; '.join('%s (%s)' % (g.get('name'), g.get('kind')) for g in GPU))
        add('Arbeiter: %s' % '; '.join('%s=%s%s' % (w.get('slot'), w.get('name'), '' if w.get('ok') else ' (aus)') for w in WORKERS))
    except Exception:  # noqa: BLE001
        pass
    if c.get('bench'):
        add('Hardware-Test: %s' % json.dumps(c.get('bench'), ensure_ascii=False)[:600])
    add('')
    add('--- Anzeige im Programm (vom Fenster gemessen) ---')
    for k, v in (client or {}).items():
        if k != 'log':
            add('%s: %s' % (k, json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v))
    add('')
    add('--- Letzte Meldungen im Programm ---')
    for x in (client or {}).get('log') or []:
        add('  ' + str(x))
    text = '\n'.join(L)
    out = None
    dirs = [folder] if folder else [Path(os.environ.get('USERPROFILE', str(Path.home()))) / 'Desktop', Path.home() / 'OneDrive' / 'Desktop', Path.home() / 'Desktop', HOME]
    for d in dirs:
        try:
            if folder:
                d.mkdir(parents=True, exist_ok=True)
            if d.is_dir():
                out = d / ('Butchies-Systemprotokoll_%s.txt' % time.strftime('%Y-%m-%d_%H-%M'))
                out.write_text(text, encoding='utf-8')
                break
        except OSError:
            out = None
    return {'text': text, 'path': str(out) if out else ''}


def ram_gb():
    try:
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong),
                        ('ullAvailPhys', ctypes.c_ulonglong), ('a', ctypes.c_ulonglong), ('b', ctypes.c_ulonglong), ('c', ctypes.c_ulonglong),
                        ('d', ctypes.c_ulonglong), ('e', ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return round(m.ullTotalPhys / 1024 ** 3, 1)
    except Exception:  # noqa: BLE001
        return 0


def auto_setup():
    """KI-Einrichtung: nach jeder neuen Installation/Version einmal das System prüfen und passend einstellen."""
    try:
        HW_DONE.wait(60)
        c = load_config()
        if c.get('setupver') == VERSION:
            return
        notes, upd = [], {}
        mons = monitor_adapters()
        mixed = len({m[4] for m in mons}) > 1
        if len(mons) > 1:
            notes.append('%d Monitore erkannt (%s).' % (len(mons), ' + '.join(sorted({m[4] for m in mons}))))
        if mixed:
            upd['dualsoft'] = True
            notes.append('Monitore hängen an verschiedenen Grafikkarten → bei „2 Monitore“ zeichnet die Oberfläche fest auf der Prozessor-Grafik (Radeon 760M), damit nichts hängt und Animationen flüssig bleiben.')
        ok = [w for w in WORKERS if w.get('ok')]
        if ok:
            notes.append('Umwandeln mit: %s.' % ', '.join(w.get('name') for w in ok))
        hw = [k for k in ('hevc_amf', 'hevc_nvenc', 'hevc_qsv') if HW.get(k)]
        if hw:
            notes.append('H.265 über die Grafikkarte verfügbar (%s) – viel schneller als über den Prozessor.' % ', '.join(hw))
        r = ram_gb()
        if r:
            notes.append('Arbeitsspeicher: %s GB%s' % (r, ' – genug für mehrere Filme gleichzeitig.' if r >= 12 else ' – eher knapp, die KI wandelt vorsichtiger um.'))
        if not c.get('bench'):
            notes.append('Hardware-Test startet gleich von selbst (ca. 1 Min.) – danach verteilt die KI die Filme nach echten Messwerten.')
        else:
            notes.append('Hardware-Test vom letzten Mal übernommen.')
        try:
            pr = syscheck({}, folder=HOME / 'protokolle')
            notes.append('Systemprotokoll gespeichert.')
            upd['setupprot'] = pr.get('path', '')
        except Exception:  # noqa: BLE001
            pass
        upd['setup'] = {'ver': VERSION, 'at': int(time.time()), 'notes': notes, 'mixed': mixed, 'ram': r, 'mons': len(mons)}
        upd['setupver'] = VERSION
        update_config(**upd)
    except Exception as ex:  # noqa: BLE001
        print('KI-Einrichtung:', ex, flush=True)


SOFT = [False]     # Zeichnen ohne Grafikkarte
IGPU_UI = [False]  # Oberfläche fest auf der Prozessor-Grafik (für 2 Monitore an verschiedenen Grafikkarten)


class Dual:
    """Zwei-Monitor-Ansicht: Hauptfenster = Studio, zweites Fenster = Ordner-Abgleich + normaler Player."""

    def __init__(self, frame, url, make_api):
        self.frame, self.url, self.make_api = frame, url, make_api
        self.f2 = WinFrame()

    def mons(self):
        try:
            return self.frame.monitors()
        except Exception:  # noqa: BLE001
            return []

    def extra(self):
        """Der andere Monitor (nicht der, auf dem das Studio gerade ist)."""
        mons = self.mons()
        cur = self.frame._cur_monitor()
        rest = [m for m in mons if m != cur]
        return cur, (rest[0] if rest else None)

    def info(self):
        c = load_config()
        cur, ex = self.extra()
        side = 'l'
        if cur and ex:
            side = 'l' if ex[0] + ex[2] / 2 < cur[0] + cur[2] / 2 else 'r'
        return {'n': len(self.mons()), 'on': bool(c.get('dual')), 'side': side, 'dir': c.get('dualdir') or 'auto', 'open': bool(WIN2[0]),
                'mixed': mixed_gpus(), 'soft': SOFT[0], 'igpu': IGPU_UI[0], 'gpumode': c.get('dualgpu') or 'igpu'}

    def prepare(self, mini=False):
        """Fenster 2 unsichtbar vorbereiten (lädt im Hintergrund), damit es beim Flash sofort da ist."""
        if WIN2[0]:
            return True
        cur, ex = self.extra()
        if not ex:
            return False
        import webview
        u = self.url.replace('/#', '/?m2=1&mini=1#' if mini else '/?m2=1#', 1)
        w = webview.create_window(APP_NAME + (' – Mini-PC' if mini else ' – Ordner-Abgleich'), u, x=ex[0] + 40, y=ex[1] + 40, width=min(1400, ex[2] - 80),
                                  height=min(900, ex[3] - 80), min_size=(960, 620), frameless=True, easy_drag=False, hidden=True,
                                  background_color='#000000', js_api=self.make_api('m2'), text_select=True)
        self.f2 = WinFrame()
        self.f2.win = w
        WIN2[0] = w

        def on_loaded(*a):
            try:
                from webview.dom import DOMEventHandler

                def on_drop(ev):
                    files = (ev.get('dataTransfer') or {}).get('files') or []
                    paths = [f.get('pywebviewFullPath') for f in files if f.get('pywebviewFullPath')]
                    if paths:
                        w.evaluate_js('window.nativeDrop && window.nativeDrop(%s)' % json.dumps(paths))
                w.dom.document.events.drop += DOMEventHandler(on_drop, True, True)
            except Exception:  # noqa: BLE001
                pass
        w.events.loaded += on_loaded
        return True

    def show(self):
        """Beim Flash: Fenster 2 auf dem anderen Monitor maximiert zeigen und dort die Ankunft abspielen."""
        if not WIN2[0] and not self.prepare():
            return False
        cur, ex = self.extra()
        w = WIN2[0]
        try:
            w.show()
            time.sleep(0.05)
            f = self.f2
            f.hwnd = 0
            f.saved = None
            if ex:
                f._place(ex[0] + 40, ex[1] + 40, ex[2] - 80, ex[3] - 80)
            f.toggle_max()
        except Exception as ex2:  # noqa: BLE001
            print('Fenster 2:', ex2, flush=True)
        return True

    def hide(self):
        w = WIN2[0]
        WIN2[0] = None
        if w:
            try:
                w.destroy()
            except Exception:  # noqa: BLE001
                pass
        return True

    def swap(self):
        """Monitore tauschen: Studio und Ordner-Abgleich wechseln den Bildschirm."""
        cur, ex = self.extra()
        if not (cur and ex):
            return False
        for f, m in ((self.frame, ex), (self.f2 if WIN2[0] else None, cur)):
            if not f:
                continue
            full = bool(f.full)
            f.full = None
            f.saved = None
            f._place(m[0] + 40, m[1] + 40, m[2] - 80, m[3] - 80)
            f.toggle_max()
            if full:
                f.toggle_full()
        self.frame.save_state()
        return True

    # ---- EIN Fenster über beide Monitore (Zwei-Monitor-Ansicht ohne zweites Fenster) ----
    def work_of(self, mon):
        """Arbeitsfläche (ohne Taskleiste) eines Monitors."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32

        class MI(ctypes.Structure):
            _fields_ = [('cbSize', wintypes.DWORD), ('rcMonitor', wintypes.RECT), ('rcWork', wintypes.RECT), ('dwFlags', wintypes.DWORD)]
        u.MonitorFromPoint.restype = wintypes.HANDLE
        u.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
        u.GetMonitorInfoW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MI)]
        mi = MI()
        mi.cbSize = ctypes.sizeof(MI)
        u.GetMonitorInfoW(u.MonitorFromPoint(wintypes.POINT(mon[0] + mon[2] // 2, mon[1] + mon[3] // 2), 2), ctypes.byref(mi))
        w = mi.rcWork
        return (w.left, w.top, w.right - w.left, w.bottom - w.top)

    def span_set(self, on):
        f = self.frame
        ev = getattr(f, 'fit_done', None)
        if ev is not None:
            ev.wait(4)                # sonst schiebt das Start-Einpassen das Fenster wieder auf einen Monitor zurück
        if on:
            mons = self.mons()
            if len(mons) < 2:
                return None
            main = tuple(getattr(f, 'span', None) or f._cur_monitor() or mons[0])
            other = next((m for m in mons if tuple(m) != main), None)
            a, b = self.work_of(main), self.work_of(other)
            x, y = min(a[0], b[0]), min(a[1], b[1])
            x2, y2 = max(a[0] + a[2], b[0] + b[2]), max(a[1] + a[3], b[1] + b[3])
            f.full = None
            f.saved = f.saved or f._rect()
            f.span = main
            f._place(x, y, x2 - x, y2 - y)
            # kleiner Ruck: zwingt WebView2, seine Fläche (Zeichnen + Mausklicks) wirklich auf die neue Größe zu setzen
            time.sleep(0.06)
            f._place(x, y, x2 - x - 1, y2 - y)
            time.sleep(0.06)
            f._place(x, y, x2 - x, y2 - y)
            sc = f._scale() or 1
            rel = lambda r: [round((r[0] - x) / sc), round((r[1] - y) / sc), round(r[2] / sc), round(r[3] / sc)]
            return {'main': rel(a), 'other': rel(b), 'side': 'l' if b[0] < a[0] else 'r'}
        main = getattr(f, 'span', None)
        f.span = None
        if main:
            f.saved = f.saved or [main[0] + 40, main[1] + 40, main[2] - 80, main[3] - 80]
            f._place(*self.work_of(main))
        return True

    # ---- Wechsel in andere Apps: Zwei-Monitor-Ansicht auf den Hauptmonitor zurück ----
    def focus_loop(self):
        """Läuft im Hintergrund: Ist das Programm über beide Monitore aufgezogen und der Nutzer wechselt
        (Alt+Tab, Windows-Taste, Klick in eine andere App) länger als 1,5 s weg, zieht es sich auf den
        Hauptmonitor zurück. Kommt er zurück, geht es wieder über beide Monitore."""
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        me = os.getpid()
        away_since, away = 0.0, False
        while True:
            time.sleep(0.3)
            try:
                if self.bg:
                    away_since = 0.0
                    continue
                fg = u.GetForegroundWindow()
                pid = wintypes.DWORD()
                u.GetWindowThreadProcessId(fg, ctypes.byref(pid))
                mine = pid.value == me
                if not away:
                    if getattr(self.frame, 'span', None) and not mine:
                        away_since = away_since or time.time()
                        if time.time() - away_since > 1.5:
                            away = True
                            self.to('main', 'window.spanAway && spanAway()')
                    else:
                        away_since = 0.0
                elif mine and fg == self.frame.handle():
                    away, away_since = False, 0.0
                    self.to('main', 'window.spanBack && spanBack()')
            except Exception:  # noqa: BLE001
                pass

    # ---- Hintergrund-Modus: das ganze Programm als lebendiges Desktop-Hintergrundbild ----
    bg = False

    def _workerw(self):
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        progman = u.FindWindowW('Progman', None)
        res = ctypes.c_size_t()
        u.SendMessageTimeoutW(progman, 0x052C, 0xD, 0x1, 0, 1000, ctypes.byref(res))
        u.SendMessageTimeoutW(progman, 0x052C, 0, 0, 0, 1000, ctypes.byref(res))
        found = [0]
        proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(h, lp):
            if u.FindWindowExW(h, 0, 'SHELLDLL_DefView', None):
                w = u.FindWindowExW(0, h, 'WorkerW', None)      # klassisch: WorkerW hinter den Symbolen
                if w:
                    found[0] = w
            return True
        u.EnumWindows(proc(cb), 0)
        if found[0]:
            return found[0], False
        w = u.FindWindowExW(progman, 0, 'WorkerW', None)          # Windows 11 24H2: WorkerW unter Progman
        return (w or progman), True

    def bg_set(self, on):
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.SetParent.restype = wintypes.HWND
        f = self.frame
        h = f.handle()
        if on and not self.bg:
            rect = f._rect()
            parent, new = self._workerw()
            if not parent:
                return False
            vx, vy = u.GetSystemMetrics(76), u.GetSystemMetrics(77)
            self.bg_rect = rect
            u.SetParent(h, parent)
            x, y = rect[0] - vx, rect[1] - vy
            if new:                                   # 24H2: hinter die Desktop-Symbole legen
                dv = u.FindWindowExW(parent, 0, 'SHELLDLL_DefView', None) or u.FindWindowExW(u.GetParent(parent), 0, 'SHELLDLL_DefView', None)
                u.SetWindowPos(h, dv or 1, x, y, rect[2], rect[3], 0x0010 | 0x0040)
            else:
                u.SetWindowPos(h, 1, x, y, rect[2], rect[3], 0x0010 | 0x0040)
            self.bg = True
            if self.proxy:
                u.PostMessageW(self.proxy, 0x0401, 0, 0)
            return True
        if not on and self.bg:
            self.bg = False
            if self.proxy:
                u.PostMessageW(self.proxy, 0x0402, 0, 0)
            u.SetParent(h, 0)
            r = getattr(self, 'bg_rect', None) or f._rect()
            u.SetWindowPos(h, 0, r[0], r[1], r[2], r[3], 0x0040)
            try:
                u.ShowWindow(h, 9)
                u.SetForegroundWindow(h)
            except Exception:  # noqa: BLE001
                pass
            self.to('main', 'window.bgBack && bgBack()')
            return True
        return self.bg

    proxy = 0

    def hotkey_loop(self):
        """Strg+Alt+B holt das Programm aus dem Hintergrund zurück (oder schickt es hinein).
        Dazu ein kleines Stellvertreter-Fenster: Solange das Programm Hintergrund ist, steht es unten in der
        Taskleiste (und bei Alt+Tab) – ein Klick darauf holt das Programm wieder nach vorne."""
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        LRESULT = ctypes.c_ssize_t
        WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        u.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        u.DefWindowProcW.restype = LRESULT

        def back():
            try:
                self.bg_set(False)
            except Exception:  # noqa: BLE001
                pass

        def wndproc(h, m, wp, lp):
            if m == 0x0401:                      # zeigen (minimiert in der Taskleiste)
                u.ShowWindow(h, 7)
                return 0
            if m == 0x0402:                      # verstecken
                u.ShowWindow(h, 0)
                return 0
            if (m == 0x0112 and (wp & 0xFFF0) == 0xF120) or (m == 0x0006 and wp & 0xFFFF) or m == 0x0010:
                if self.bg:                      # Klick in der Taskleiste / Alt+Tab / Schließen -> Programm nach vorne
                    u.ShowWindow(h, 0)
                    threading.Thread(target=back, daemon=True).start()
                    return 0
            return u.DefWindowProcW(h, m, wp, lp)
        self._wndproc = WNDPROC(wndproc)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [('style', wintypes.UINT), ('lpfnWndProc', WNDPROC), ('cbClsExtra', ctypes.c_int), ('cbWndExtra', ctypes.c_int),
                        ('hInstance', wintypes.HINSTANCE), ('hIcon', wintypes.HICON), ('hCursor', wintypes.HANDLE), ('hbrBackground', wintypes.HBRUSH),
                        ('lpszMenuName', wintypes.LPCWSTR), ('lpszClassName', wintypes.LPCWSTR)]
        try:
            hinst = k.GetModuleHandleW(None)
            ico = ctypes.windll.shell32.ExtractIconW(hinst, sys.executable, 0) or 0
            wc = WNDCLASSW(0, self._wndproc, 0, 0, hinst, ico, 0, 0, None, 'BVCBackProxy')
            u.RegisterClassW(ctypes.byref(wc))
            u.CreateWindowExW.restype = wintypes.HWND
            self.proxy = u.CreateWindowExW(0x00040000, 'BVCBackProxy', APP_NAME + ' – zurückholen', 0x00CF0000, -32000, -32000, 200, 100,
                                           None, None, hinst, None) or 0
        except Exception as ex:  # noqa: BLE001
            print('Taskleisten-Knopf:', ex, flush=True)
        u.RegisterHotKey(None, 0xB7, 0x0002 | 0x0001 | 0x4000, ord('B'))
        msg = wintypes.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message != 0x0312:
                u.TranslateMessage(ctypes.byref(msg))
                u.DispatchMessageW(ctypes.byref(msg))
                continue
            if msg.message == 0x0312:
                try:
                    if self.bg:
                        self.bg_set(False)
                    else:
                        self.to('main', 'window.bgGo && bgGo()')
                except Exception:  # noqa: BLE001
                    pass

    # ---- Extra-Fenster (Dialoge) auf einen anderen Monitor auslagern ----
    def monitors(self):
        cur = self.frame._cur_monitor()
        m2 = None
        if WIN2[0]:
            try:
                m2 = self.f2._cur_monitor()
            except Exception:  # noqa: BLE001
                m2 = None
        return [{'i': i, 'x': m[0], 'y': m[1], 'w': m[2], 'h': m[3], 'main': m == cur, 'm2': m == m2} for i, m in enumerate(self.mons())]

    def pop_open(self, did, title, mon, w, h):
        mons = self.mons()
        if not mons:
            return False
        m = mons[max(0, min(int(mon), len(mons) - 1))]
        w, h = int(min(max(w, 480), m[2] - 60)), int(min(max(h, 320), m[3] - 80))
        x, y = m[0] + (m[2] - w) // 2, m[1] + (m[3] - h) // 2
        old = POPS.get(did)
        if old:
            try:
                f = old['f']
                f.hwnd = 0
                f._place(x, y, w, h)
                old['win'].show()
                return True
            except Exception:  # noqa: BLE001
                POPS.pop(did, None)
        import webview
        u = self.url.replace('/#', '/?pop=%s#' % urllib.parse.quote(did), 1)
        win = webview.create_window(str(title) or APP_NAME, u, x=x, y=y, width=w, height=h, min_size=(420, 300), resizable=True,
                                    background_color='#000000', js_api=self.make_api('pop:' + did), text_select=True)
        f = WinFrame()
        f.win = win
        POPS[did] = {'win': win, 'f': f, 'bye': False}

        def closed(*a):
            rec = POPS.pop(did, None)
            if rec and not rec.get('bye'):
                self.to('main', 'window.popGone && popGone(%s)' % json.dumps(did))
        win.events.closed += closed
        return True

    def pop_close(self, did):
        rec = POPS.pop(did, None)
        if rec:
            rec['bye'] = True
            try:
                rec['win'].destroy()
            except Exception:  # noqa: BLE001
                pass
        return True

    def to(self, target, js):
        if target.startswith('pop:'):
            rec = POPS.get(target[4:])
            w = rec['win'] if rec else None
        else:
            w = WIN2[0] if target == 'm2' else self.frame.win
        if not w:
            return False
        try:
            w.evaluate_js(js)
        except Exception:  # noqa: BLE001
            return False
        return True


def native_window(url):
    if os.name != 'nt' and '--native' not in sys.argv:
        return False
    try:
        import webview
    except Exception:  # noqa: BLE001
        return False
    frame = WinFrame()
    CLOSE_APP[0] = lambda: frame.close()
    NATIVE[0] = True
    # Zeichnen nicht drosseln: Chromium hält ein Fenster über zwei Monitore sonst teilweise für „verdeckt“
    # (Studio auf dem zweiten Monitor) und malt die andere Seite erst nach einem Fensterwechsel neu.
    flags = '--disable-features=CalculateNativeWinOcclusion --disable-backgrounding-occluded-windows --disable-renderer-backgrounding --disable-background-timer-throttling'
    # 2 Monitore an verschiedenen Grafikkarten: ohne Grafikkarten-Beschleunigung zeichnen -> keine Kopier-Hänger zwischen den Karten
    cfg = load_config()
    mode = cfg.get('dualgpu') or 'igpu'
    if cfg.get('dual') and mixed_gpus():
        if mode == 'soft':                     # ganz ohne Grafikkarte (sicher, Animationen weniger flüssig)
            flags += ' --disable-gpu --disable-gpu-compositing'
            SOFT[0] = True
            webview_on_igpu(False)
        else:                                  # Standard: alles auf der Prozessor-Grafik (Haupt-Grafik) zeichnen – flüssig
            webview_on_igpu(True)
            IGPU_UI[0] = True
    else:
        webview_on_igpu(False)
    # immer frisch setzen – beim Neustart erbt das neue Programm sonst die alten Schalter (ohne --disable-gpu)
    os.environ['WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS'] = flags

    class Api:
        def __init__(self, role='main'):
            self.role = role

        def _f(self):
            return dual.f2 if self.role == 'm2' else frame

        def minimize(self):
            self._f().minimize()

        def dual_info(self):
            try:
                d = dual.info()
                d['role'] = self.role
                return d
            except Exception:  # noqa: BLE001
                return {'n': 1, 'on': False, 'side': 'l', 'dir': 'auto', 'role': self.role}

        def dual_set(self, on):
            update_config(dual=bool(on))
            if not on:
                dual.hide()
            return True

        def dual_dir(self, d):
            update_config(dualdir=str(d) if d in ('auto', 'l', 'r') else 'auto')
            return True

        def dual_prepare(self, mini=False):
            try:
                return dual.prepare(bool(mini))
            except Exception as ex:  # noqa: BLE001
                print('Fenster 2:', ex, flush=True)
                return False

        def dual_show(self):
            return dual.show()

        def dual_hide(self):
            return dual.hide()

        def dual_swap(self):
            try:
                return dual.swap()
            except Exception:  # noqa: BLE001
                return False

        def send(self, target, js):
            return dual.to(str(target), str(js))

        def span_set(self, on):
            try:
                return dual.span_set(bool(on))
            except Exception as ex:  # noqa: BLE001
                print('Zwei-Monitor:', ex, flush=True)
                return None

        def bg_set(self, on):
            try:
                return dual.bg_set(bool(on))
            except Exception as ex:  # noqa: BLE001
                print('Hintergrund:', ex, flush=True)
                return False

        def diag(self):
            try:
                ctypes = __import__('ctypes')
                from ctypes import wintypes
                u = ctypes.windll.user32
                h = frame.handle()
                kids = []
                proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

                def cb(c, lp):
                    r = wintypes.RECT()
                    u.GetWindowRect(c, ctypes.byref(r))
                    buf = ctypes.create_unicode_buffer(64)
                    u.GetClassNameW(c, buf, 64)
                    kids.append([buf.value, r.left, r.top, r.right - r.left, r.bottom - r.top])
                    return True
                u.EnumChildWindows(h, proc(cb), 0)
                return {'win': frame._rect(), 'span': list(getattr(frame, 'span', None) or []), 'mons': monitor_adapters(), 'soft': SOFT[0],
                        'scale': frame._scale(), 'kids': kids[:8], 'bg': dual.bg}
            except Exception as ex:  # noqa: BLE001
                return {'err': str(ex)}

        def gpu_mode(self, m):
            update_config(dualgpu='soft' if m == 'soft' else 'igpu')
            return True

        def restart(self):
            """Programm neu starten (z. B. damit die Zwei-Monitor-Anzeige ohne Grafikkarten-Kopie läuft)."""
            try:
                args = [sys.executable] + ([] if getattr(sys, 'frozen', False) else [os.path.abspath(sys.argv[0])]) + [a for a in sys.argv[1:]]
                subprocess.Popen(args, close_fds=True, creationflags=0x00000008 if os.name == 'nt' else 0)
            except Exception as ex:  # noqa: BLE001
                print('Neustart:', ex, flush=True)
                return False
            threading.Timer(0.3, frame.close).start()
            return True

        def monitors(self):
            try:
                return dual.monitors()
            except Exception:  # noqa: BLE001
                return []

        def pop_open(self, did, title, mon, w=900, h=700):
            try:
                return dual.pop_open(str(did), str(title), int(mon), int(w), int(h))
            except Exception as ex:  # noqa: BLE001
                print('Extra-Fenster:', ex, flush=True)
                return False

        def pop_close(self, did):
            return dual.pop_close(str(did))

        def toggle_max(self):
            return self._f().toggle_max()

        def is_max(self):
            return self._f().is_max()

        def drag(self):
            self._f().drag()

        def resize(self, edge):
            self._f().resize(str(edge))

        def close(self):
            if self.role.startswith('pop:'):
                return dual.pop_close(self.role[4:])
            if self.role == 'm2':
                return dual.to('main', 'dualToggle()')   # nur Monitor 2 schließen, Programm läuft weiter
            frame.close()

        def toggle_fullscreen(self):
            try:
                r = self._f().toggle_full()
                frame.save_state()
                return r
            except Exception:  # noqa: BLE001
                return False

        def is_full(self):
            return bool(self._f().full)

        def fit_full(self):
            try:
                return self._f().fit_full()
            except Exception:  # noqa: BLE001
                return False

        def next_monitor(self):
            try:
                if self.role == 'm2' or WIN2[0]:
                    return dual.swap()
                r = frame.next_monitor()
                frame.save_state()
                return r
            except Exception:  # noqa: BLE001
                return False

        def monitor_count(self):
            try:
                return len(frame.monitors())
            except Exception:  # noqa: BLE001
                return 1

        def pick_folder(self, start=''):
            try:
                res = self._f().win.create_file_dialog(webview.FOLDER_DIALOG, directory=start or '')
            except Exception:  # noqa: BLE001
                return ''
            return res[0] if res else ''

    # Programm startet immer bildschirmfüllend (maximiert, Taskleiste bleibt sichtbar); F11 = echtes Vollbild
    win = webview.create_window(APP_NAME, url, width=1400, height=920, min_size=(960, 620), frameless=True, easy_drag=False,
                                background_color='#0d0a05', js_api=Api(), text_select=True)
    frame.win = win
    dual = Dual(frame, url, Api)
    WIN[0] = win

    def on_loaded(*a):
        # Ziehen & Ablegen: WebView2 gibt den echten Pfad nur über pywebview heraus
        try:
            from webview.dom import DOMEventHandler

            def on_drop(ev):
                files = (ev.get('dataTransfer') or {}).get('files') or []
                paths = [f.get('pywebviewFullPath') for f in files if f.get('pywebviewFullPath')]
                if paths:
                    win.evaluate_js('window.nativeDrop && window.nativeDrop(%s)' % json.dumps(paths))
            win.dom.document.events.drop += DOMEventHandler(on_drop, True, True)
        except Exception as ex:  # noqa: BLE001
            print('Drop-Handler:', ex, flush=True)
    win.events.loaded += on_loaded

    def start_taskbar():
        time.sleep(2)
        frame.handle()
        taskbar_loop(frame)
    threading.Thread(target=start_taskbar, daemon=True).start()
    if os.name == 'nt':
        threading.Thread(target=dual.focus_loop, daemon=True).start()
        threading.Thread(target=dual.hotkey_loop, daemon=True).start()

    frame.fit_done = threading.Event()

    def fit():
        time.sleep(0.4)
        try:
            if not getattr(frame, 'span', None):
                if not frame.is_max():
                    frame.toggle_max()
                frame.restore_state()
        except Exception:  # noqa: BLE001
            pass
        finally:
            frame.fit_done.set()      # erst danach darf die Zwei-Monitor-Ansicht das Fenster aufziehen
    if os.name == 'nt':
        win.events.shown += lambda *a: threading.Thread(target=fit, daemon=True).start()
    try:
        webview.start(gui='edgechromium' if os.name == 'nt' else None, private_mode=False, storage_path=str(HOME / 'webview'))
    except Exception:  # noqa: BLE001
        return False
    return True




# ---------- Selbsttest (läuft im GitHub-Build auf echtem Windows) ----------
def selftest():
    ok = True

    def check(name, cond, info=''):
        nonlocal ok
        print(('OK   ' if cond else 'FEHLER ') + name + (' – ' + str(info) if info else ''), flush=True)
        ok = ok and bool(cond)
    print('%s %s Selbsttest' % (APP_NAME, VERSION), flush=True)
    check('ffmpeg + ffprobe gefunden', FFMPEG and FFPROBE, FFMPEG)
    hw_check()
    check('x264 + x265 vorhanden', HW.get('libx264') and HW.get('libx265'), {k: v for k, v in HW.items() if v})
    print('     Filter: %s' % FILTERS, flush=True)
    work = STAGE / 'selftest'
    work.mkdir(parents=True, exist_ok=True)
    srt = work / 'sub.srt'
    srt.write_text('1\n00:00:01,000 --> 00:00:03,000\nHallo Welt\n', encoding='utf-8')
    src = work / 'Testfilm.2020.German.1080p.mkv'
    r = run([FFMPEG, '-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=1280x720:r=25:d=8', '-f', 'lavfi', '-i',
             'sine=f=440:d=8', '-f', 'lavfi', '-i', 'sine=f=660:d=8', '-i', str(srt), '-map', '0', '-map', '1', '-map', '2', '-map', '3',
             '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-c:s', 'srt',
             '-metadata:s:a:0', 'language=ger', '-metadata:s:a:1', 'language=eng', '-metadata:s:s:0', 'language=ger', str(src)], timeout=120)
    check('Testvideo erzeugt', r.returncode == 0, r.stderr.decode('utf-8', 'replace')[-200:])
    e = file_entry(src)
    TASKS['fmt'] = {'state': 'läuft'}
    task_fmt('fmt', [str(src), str(src) + '.fehlt'])
    fr = TASKS['fmt']['result']
    check('Format-Prüfung', bool(fr[str(src)].get('vcodec')) and 'err' in fr[str(src) + '.fehlt'])
    check('Prüf-Angaben für Echo Show', e.get('pix') == 'yuv420p' and e.get('trc') is not None and e['tracks']['audio'][0]['codec'] == 'AAC', e.get('pix'))
    check('Datei prüfen (ffprobe)', e.get('w') == 1280 and len(e['tracks']['audio']) == 2 and len(e['tracks']['subs']) == 1 and not e.get('bad'),
          {k: e.get(k) for k in ('w', 'h', 'dur', 'fps', 'bad')})
    vargs = ['-c:v', 'libx265', '-preset', 'fast', '-profile:v', 'main10', '-pix_fmt', 'yuv420p10le', '-b:v', '800k', '-maxrate', '1280k',
             '-bufsize', '2560k', '-vf', 'scale=960:540:flags=lanczos']
    base = ['-i', '{IN}', '-map', '0:v:0', '-map', '0:a:0', '-map', '0:s:0', '-map_chapters', '0']
    p1 = base + vargs + ['-x265-params', 'pass=1:stats=ffpass.log', '-an', '-sn', '-f', 'null', '{NULL}']
    p2 = base + vargs + ['-x265-params', 'pass=2:stats=ffpass.log', '-c:a', 'aac', '-b:a:0', '160k', '-c:s', 'copy', '{OUT}']
    outd = work / 'out'
    j = new_job({'id': e['id'], 'passes': [p1, p2], 'outname': 'Testfilm (2020).mkv', 'outdir': str(outd)})
    with QLOCK:
        QUEUE.remove(j['id'])
    run_job(j)
    check('Umwandeln H.265 2-Pass', j['state'] == 'fertig' and Path(j['out']).is_file(), j.get('error') or j.get('out'))
    if j['state'] == 'fertig':
        o = probe(j['out'])
        check('Ergebnis lesbar', o['w'] == 960 and o['vcodec'] == 'hevc' and len(o['tracks']['audio']) == 1 and len(o['tracks']['subs']) == 1,
              {k: o.get(k) for k in ('w', 'h', 'vcodec', 'dur')})
    print('     Grafikkarten: %s' % [g['name'] + ' (' + g['kind'] + ')' for g in GPU], flush=True)
    print('     Arbeiter: %s' % [(w['slot'], w['name'], w['ok']) for w in WORKERS], flush=True)
    for slot in ('cpu', 'gpu1'):
        threading.Thread(target=worker, args=(slot,), daemon=True).start()
    fast = ['-i', '{IN}', '-map', '0:v:0', '-c:v', 'libx264', '-preset', 'ultrafast', '-an', '{OUT}']
    pj = [new_job({'id': e['id'], 'passes': [fast], 'outname': 'parallel-%s.mkv' % sl, 'outdir': str(outd), 'slot': sl}) for sl in ('cpu', 'gpu1')]
    QEVENT.set()
    both, t0 = False, time.time()
    while time.time() - t0 < 120 and any(x['state'] in ('wartet', 'läuft') for x in pj):
        both = both or all(x['state'] == 'läuft' for x in pj)
        time.sleep(0.05)
    check('Parallel umwandeln (2 Arbeiter)', all(x['state'] == 'fertig' for x in pj), [x['slot'] + ':' + x['state'] for x in pj] + ['gleichzeitig' if both else 'nacheinander'])
    tid = secrets.token_hex(4)
    TASKS[tid] = {'state': 'läuft'}
    try:
        task_vmaf(tid, e, vargs, [.5], 2)
        res = TASKS[tid]['result']
        check('Qualitäts-Messung (%s)' % res['method'], 0 < res['vmaf'] <= 100 and Path(IMGS[res['samples'][0]['after'].split('/')[-1]]).is_file(), res['vmaf'])
    except Exception as ex:  # noqa: BLE001
        check('Qualitäts-Messung', False, ex)
    TASKS[tid] = {'state': 'läuft'}
    try:
        task_abshot(tid, e, vargs, .5)
        check('Vorher/Nachher-Probe', Path(IMGS[TASKS[tid]['result']['after'].split('/')[-1]]).is_file())
    except Exception as ex:  # noqa: BLE001
        check('Vorher/Nachher-Probe', False, ex)
    cp = work / 'Testfilm.2020.German.1080p.x265-Butchies-Groove.mkv'
    r = run([FFMPEG, '-hide_banner', '-v', 'error', '-y', '-i', str(src), '-map', '0', '-c:v', 'libx265', '-preset', 'ultrafast', '-crf', '30',
             '-x265-params', 'log-level=error', '-c:a', 'copy', '-c:s', 'copy', str(cp)], timeout=180)
    tid = secrets.token_hex(4)
    TASKS[tid] = {'state': 'läuft'}
    try:
        task_cmpq(tid, [[str(src), str(cp)]], True)
        o = TASKS[tid]['result'][str(src) + '|' + str(cp)]
        check('Abgleich: Qualität Kopie vs. Original', r.returncode == 0 and o['b']['vc'] == 'hevc' and len(o['b']['audio']) == 2
              and 0 < o['q']['v'] <= 100 and not o['q'].get('err'), {'q': o.get('q'), 'err': o.get('err')})
    except Exception as ex:  # noqa: BLE001
        check('Abgleich: Qualität Kopie vs. Original', False, ex)
    if FILTERS['zscale']:
        r = run([FFMPEG, '-hide_banner', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=s=640x360:d=1', '-vf',
                 'format=yuv420p10le,setparams=color_primaries=bt2020:color_trc=smpte2084:colorspace=bt2020nc,' + TONEMAP,
                 '-f', 'null', '-'], timeout=60)
        check('HDR -> SDR (Tonemapping)', r.returncode == 0, r.stderr.decode('utf-8', 'replace')[-200:])
    else:
        check('HDR -> SDR (zscale fehlt)', False)
    T0 = {}
    scan(work, T=T0)
    check('Neue Datei wird erst gezeigt, wenn sie fertig ist', len(T0.get('pending', [])) > 0, '%d wartend' % len(T0.get('pending', [])))
    old = time.time() - 600
    for root_, _d, fs in os.walk(work):
        for fn in fs:
            try:
                os.utime(os.path.join(root_, fn), (old, old))
            except OSError:
                pass
    files = scan(work)
    check('Ordner scannen', any(f['name'].endswith('.mkv') for f in files), len(files))
    check('Auslastungsgrenze', load_pct() in LOAD_STEPS, '%d %%' % load_pct())
    sp = space(work)
    check('Speicher + Laufwerksart', (sp['free'] or 0) > 0, '%s %s' % (sp['kind'], sp['free']))
    try:
        scan(work, T={'cancel': True})
        check('Einlesen abbrechen', False)
    except Abort:
        check('Einlesen abbrechen', True)
    check('Prüfsumme', len(quick_hash(src)) == 16)
    check('Bild-Fingerabdruck', (frame_bits(src) or '').count('1') > 10)
    p = popen(stream_cmd(e, 1, 0))
    got = p.stdout.read(200000)
    p.kill()
    check('Player-Stream', len(got) > 20000, len(got))
    p = popen(stream_cmd(e, 1, 0, 'strong,tv,1'))
    got = p.stdout.read(200000)
    p.kill()
    check('Player-Stream mit Ton-Aufbereiter', len(got) > 20000, len(got))
    s51 = work / 'ton51.mkv'
    run([FFMPEG, '-hide_banner', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'testsrc2=s=320x180:r=25:d=4', '-f', 'lavfi', '-i',
         'sine=f=300:d=4', '-filter_complex', '[1:a]pan=5.1(side)|FL=c0|FR=c0|FC=c0|LFE=c0|SL=c0|SR=c0[a]', '-map', '0:v', '-map', '[a]',
         '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'ac3', str(s51)], timeout=60)
    e51 = file_entry(s51)
    for ch, ent in (('5.1', e51), (e['tracks']['audio'][0]['ch'], e)):
        for voice, loud, night in (('strong', 'tv', '1'), ('light', 'off', '0'), ('off', 'loud', '0')):
            tj = new_job({'id': ent['id'], 'kind': 'snd', 'outname': 'ton-%s-%s-%s.mkv' % (ch, voice, loud), 'outdir': str(outd),
                          'passes': [['-i', '{IN}', '-map', '0:v:0', '-map', '0:a:0', '-c:v', 'copy', '-c:a:0', 'eac3' if ch == '5.1' else 'aac',
                                      '-filter:a:0', '{SND:%s:%s:%s:%s}' % (ch, voice, loud, night), '{OUT}']]})
            with QLOCK:
                QUEUE.remove(tj['id'])
            run_job(tj)
            ok_ = tj['state'] == 'fertig' and probe(tj['out'])['tracks']['audio'][0]['ch'] == ch
            check('Ton-Aufbereiter %s · Stimme %s · Lautstärke %s' % (ch, voice, loud), ok_, tj.get('error', '')[-300:])
    try:
        jm = {'passes': [['-i', '{IN}', '-map', '0:a:0', '-c:a', 'eac3', '-filter:a:0', '{SND:5.1:light:tv:0:0}', '{OUT}']], 'src': str(s51), 'cancel': False}
        gm = snd_prepare(jm)
        ok_ = bool(gm) and 'volume=' in fill_args(jm['passes'][0], str(s51), 'x.mka', gm)[7]
        check('Lautstärke schnell messen (statt loudnorm)', ok_, gm)
    except Exception as ex:  # noqa: BLE001
        check('Lautstärke schnell messen (statt loudnorm)', False, ex)
    check('Statistik gespeichert', len(stats_load()) > 0, len(stats_load()))
    tid = secrets.token_hex(4)
    TASKS[tid] = {'state': 'läuft'}
    try:
        task_qsearch(tid, e, ['-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '23'], 90, 26, 'cpu', (.5,), 2, 12, 40, 4)
        rq = TASKS[tid]['result']
        check('Ziel Qualität: Stufe gesucht', 12 <= rq['crf'] <= 40 and len(rq['tried']) >= 2, '%s %s' % (rq['crf'], [(x['q'], x['v']) for x in rq['tried']]))
    except Exception as ex:  # noqa: BLE001
        check('Ziel Qualität: Stufe gesucht', False, ex)
    TASKS[tid] = {'state': 'läuft'}
    try:
        task_bench(tid, 12)
        br = TASKS[tid]['result']['res']
        check('Hardware-Test', br.get('cpu', {}).get('h265', 0) > 0, br)
    except Exception as ex:  # noqa: BLE001
        check('Hardware-Test', False, ex)
    check('Monitor-Schutz bei anderen Playern', display_wanted() in (True, False), display_wanted())
    check('Gruppen-Name erkennen', grp_new('Argylle.2024.German.DL.1080p.WEB.h264-WAYNE') == 'Argylle.2024.German.DL.1080p.WEB.h264-Butchies-Groove'
          and grp_of('Spider-Man') is None and grp_of('Urlaub 2025') is None and grp_of('Film.x265-Butchies-Groove') is None)
    try:
        gd = work / 'grp'
        gd.mkdir(exist_ok=True)
        mine_src = Path(tj['out'])
        own_add(mine_src)
        shutil.copy(mine_src, gd / 'Mein.Film.2020.German.1080p.WEB.x265-WAYNE.mkv')
        (gd / 'Mein.Film.2020.German.1080p.WEB.x265-WAYNE.de.srt').write_text('1', encoding='utf-8')
        shutil.copy(s51, gd / 'Fremd.2021.German.1080p.WEB.x264-FLUX.mkv')
        for f in gd.iterdir():
            os.utime(f, (time.time() - 900, time.time() - 900))
        tid = secrets.token_hex(4)
        TASKS[tid] = {'state': 'läuft'}
        task_grpscan(tid, str(gd), 'replace', GROUP_TAG, [])
        its = {x['name']: x for x in TASKS[tid]['result']['items']}
        ok_ = its['Mein.Film.2020.German.1080p.WEB.x265-WAYNE.mkv']['mine'] and not its['Fremd.2021.German.1080p.WEB.x264-FLUX.mkv']['mine']
        check('Eigene Filme erkennen (nur die umbenennen)', ok_, [(k, v['mine']) for k, v in its.items()])
        r = grp_rename([{'full': its['Mein.Film.2020.German.1080p.WEB.x265-WAYNE.mkv']['full'], 'new': its['Mein.Film.2020.German.1080p.WEB.x265-WAYNE.mkv']['new']}])
        check('Umbenennen mit Begleitdatei', r['renamed'] == 1 and (gd / 'Mein.Film.2020.German.1080p.WEB.x265-Butchies-Groove.de.srt').exists(), r)
        u = grp_undo()
        check('Umbenennen rückgängig', u['undone'] == 2 and (gd / 'Mein.Film.2020.German.1080p.WEB.x265-WAYNE.mkv').exists(), u)
    except Exception as ex:  # noqa: BLE001
        check('Gruppen-Namen umbenennen', False, ex)
    try:
        td = work / 'teil'
        td.mkdir(exist_ok=True)
        shutil.copy(s51, td / 'Film.2020.x265-Butchies-Groove.teil.mkv')
        shutil.copy(s51, td / 'Film.2020.x265-Butchies-Groove.mkv')
        for f in td.iterdir():
            os.utime(f, (time.time() - 9000, time.time() - 9000))
        names = [x['name'] for x in scan(str(td))]
        check('Zwischendateien (.teil) nie als Film', names == ['Film.2020.x265-Butchies-Groove.mkv'], names)
    except Exception as ex:  # noqa: BLE001
        check('Zwischendateien (.teil) nie als Film', False, ex)
    AOAC[0] = modern_standby()
    power_request(True)
    power_request(False)
    check('Ruhezustand-Sperre (Power-Request)', PREQ['h'] is None, 'moderner Standby: %s' % AOAC[0])
    ps = plan_state()
    check('Nacht-Planer', ps[0] in LOAD_STEPS, ps)
    d = disks()
    # Wiederherstellen: Löschen mit Schutzordner -> Liste -> zurückholen (Datei, Protokoll)
    dd = Path(tempfile.mkdtemp(prefix='bvc-del-'))
    global DEL_FILE, ACT_LOG
    old_df, DEL_FILE = DEL_FILE, dd / 'deleted.json'
    old_al, ACT_LOG = ACT_LOG, dd / 'Film-Protokoll.jsonl'
    try:
        (dd / 'Lib' / 'Sub').mkdir(parents=True)
        f1 = dd / 'Lib' / 'Sub' / 'Film A.mkv'
        f1.write_bytes(b'x' * 1000)
        rs = delete_items([{'path': str(f1), 'root': str(dd / 'Lib'), 'protect': True, 'by': 'Markierte löschen'}])
        li = deleted_list([str(dd / 'Lib')], with_win=False)
        check('Gelöscht -> Liste', rs[0]['ok'] and not f1.exists() and len(li) == 1 and li[0]['from'] == str(f1) and li[0]['size'] == 1000, li)
        rr = deleted_restore(li)
        check('Wiederherstellen', rr[0]['ok'] and f1.is_file() and not deleted_list([str(dd / 'Lib')], with_win=False), rr)
        al = act_read()
        check('Protokoll: gelöscht + von was + wiederhergestellt', [x['kind'] for x in al] == ['gelöscht', 'wiederhergestellt'] and al[0]['by'] == 'Markierte löschen'
              and al[0]['name'] == 'Film A.mkv' and al[0]['size'] == 1000 and al[0]['where'] == 'Ordner _Papierkorb', al)
        act_converted({'size': 500, 'slot': 'gpu1', 'src': str(dd / 'Quelle.mkv'), 'ssize': 2000, 'secs': 12.5, 'enc': 'hevc_amf', 'score': 88}, str(dd / 'Neu.mkv'))
        al = act_read()
        check('Protokoll: umgewandelt', al[-1]['kind'] == 'umgewandelt' and al[-1]['name'] == 'Neu.mkv' and al[-1]['ssize'] == 2000 and al[-1]['srcname'] == 'Quelle.mkv', al[-1])
        (dd / 'Lib' / '_Papierkorb' / 'Alt').mkdir(parents=True)
        (dd / 'Lib' / '_Papierkorb' / 'Alt' / 'Alt.mp4').write_bytes(b'y')
        li = deleted_list([str(dd / 'Lib')], with_win=False)
        rr = deleted_restore(li)
        check('Alter _Papierkorb-Inhalt zurück', len(li) == 1 and rr[0]['ok'] and (dd / 'Lib' / 'Alt' / 'Alt.mp4').is_file(), rr)
    finally:
        DEL_FILE = old_df
        ACT_LOG = old_al
        shutil.rmtree(dd, ignore_errors=True)
    check('Laufwerke', bool(d), ['%s %.0f GB frei' % (x['drive'], x['free'] / 1e9) for x in d])
    print('selftest ok' if ok else 'selftest FEHLER', flush=True)
    return ok


def main():
    if '--selftest' in sys.argv:
        ok = selftest()
        shutil.rmtree(STAGE, ignore_errors=True)
        sys.exit(0 if ok else 1)
    HOME.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=hw_check, daemon=True).start()
    mini_migrate_cinema()
    threading.Thread(target=auto_setup, daemon=True).start()
    for slot in ('cpu', 'gpu1', 'gpu2', 'mini'):
        threading.Thread(target=worker, args=(slot,), daemon=True).start()
    threading.Thread(target=mini_prefetch_loop, daemon=True).start()
    threading.Thread(target=awake_loop, daemon=True).start()
    threading.Thread(target=throttle_loop, daemon=True).start()
    threading.Thread(target=stall_loop, daemon=True).start()
    if os.name == 'nt':
        threading.Thread(target=net_loop, daemon=True).start()
    port = 0
    if '--port' in sys.argv:
        port = int(sys.argv[sys.argv.index('--port') + 1])
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    server.daemon_threads = True
    url = 'http://127.0.0.1:%d/#%s' % (server.server_address[1], TOKEN)
    print('%s %s (Bau %s) läuft: %s' % (APP_NAME, SHOW, VERSION, url if '--no-window' in sys.argv else url.split('#')[0]), flush=True)
    print('FFmpeg: %s' % (FFMPEG or 'NICHT GEFUNDEN'), flush=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if '--check-native' in sys.argv:
        import webview  # noqa: F401
        if os.name == 'nt':
            from webview.platforms import winforms, edgechromium  # noqa: F401
        from webview.dom import DOMEventHandler  # noqa: F401
        print('native ok', flush=True)
        return
    try:
        if '--no-window' not in sys.argv:
            if native_window(url):
                stop_all()
                time.sleep(0.5)
                return
            open_window(url)
        while True:
            time.sleep(5)
            if '--no-window' not in sys.argv and not busy() and time.time() - LAST_PING[0] > 40:
                break
    except KeyboardInterrupt:
        pass
    finally:
        stop_all()
        time.sleep(0.3)
        shutil.rmtree(STAGE, ignore_errors=True)


if __name__ == '__main__':
    main()
