"""Shared helpers for Podcast Moments Studio tools (paths, ffmpeg, transcripts, license)."""
import json, os, re, shutil, subprocess, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(TOOLS)
ROOT = os.path.dirname(STUDIO)
DATA = os.path.join(STUDIO, 'data')
PROJECTS = os.path.join(STUDIO, 'projects')
TRANSCRIPTS = os.path.join(DATA, 'transcripts')
VIDEOS = os.path.join(DATA, 'videos')
FONTS = os.path.join(STUDIO, 'templates', 'fonts')
PY = sys.executable


# ---- license (HARD): har tool shuru mein. tools/license.py kabhi edit/bypass mat karo ----
def _license_gate():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import license as _lic
    _lic.require()


_license_gate()


def count_video(secs=0, kind='video'):
    """Ek poori (final) video bani -> license server ko ginti. Kabhi fail/rokta nahi."""
    try:
        sys.path.insert(0, os.path.join(ROOT, 'tools'))
        import license as _lic
        _lic.count_video(secs, kind)
    except Exception:
        pass


def config():
    """studio/config.env (optional, student ka apna) -> dict. Koi key zaroori nahi."""
    cfg = {}
    p = os.path.join(STUDIO, 'config.env')
    if os.path.exists(p):
        for ln in open(p, encoding='utf8'):
            ln = ln.strip()
            if ln and not ln.startswith('#') and '=' in ln:
                k, v = ln.split('=', 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    return cfg


def need(prog):
    if not shutil.which(prog):
        sys.exit(f'❌ {prog} nahi mila. `python3 CHECK-MY-PC.py --fix` chalao.')


def run(cmd, quiet=True, check=True):
    r = subprocess.run(cmd, capture_output=quiet, text=True)
    if check and r.returncode != 0:
        tail = (r.stderr or '')[-1500:] if quiet else ''
        sys.exit(f'❌ command fail: {" ".join(map(str, cmd[:6]))} ...\n{tail}')
    return r


def ytdlp():
    """yt-dlp command (binary ya python module)."""
    if shutil.which('yt-dlp'):
        return ['yt-dlp']
    return [PY, '-m', 'yt_dlp']


def duration(path):
    r = run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def video_size(path):
    r = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
             '-of', 'csv=p=0:s=x', path])
    try:
        w, h = r.stdout.strip().split('x')[:2]
        return int(w), int(h)
    except ValueError:
        return 1920, 1080


def vid_id(s):
    """URL / id -> 11-char YouTube id (warna jaisa diya)."""
    m = re.search(r'(?:v=|youtu\.be/|shorts/|live/)([\w-]{11})', s)
    if m:
        return m.group(1)
    return s if re.fullmatch(r'[\w-]{11}', s) else s


def project_dir(name, make=True):
    p = os.path.join(PROJECTS, re.sub(r'[^\w.-]+', '-', name).strip('-'))
    if make:
        os.makedirs(os.path.join(p, 'src'), exist_ok=True)
        os.makedirs(os.path.join(p, 'out'), exist_ok=True)
    return p


def hms(t):
    t = max(0, float(t))
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f'{h}:{m:02d}:{s:05.2f}' if h else f'{m}:{s:05.2f}'


def ts_short(t):
    t = int(max(0, t))
    return f'{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}' if t >= 3600 else f'{t // 60}:{t % 60:02d}'


def parse_t(s):
    """'1:02:03.5' / '62:03' / '3723.5' -> seconds."""
    if isinstance(s, (int, float)):
        return float(s)
    s = str(s).strip()
    if ':' not in s:
        return float(s)
    sec = 0.0
    for part in s.split(':'):
        sec = sec * 60 + float(part)
    return sec


def load_transcript(vid):
    """studio/data/transcripts/<id>.json -> {'segments': [{'s','e','text','words':[{'s','e','w'}]}], ...}"""
    p = os.path.join(TRANSCRIPTS, f'{vid}.json')
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding='utf8'))


def save_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def font_path():
    """Caption / thumbnail font: repo ka font, warna system bold font."""
    cands = [os.path.join(FONTS, f) for f in ('Anton-Regular.ttf', 'BebasNeue-Regular.ttf')] + [
        '/System/Library/Fonts/Supplemental/Impact.ttf', '/Library/Fonts/Impact.ttf',
        'C:/Windows/Fonts/impact.ttf', '/System/Library/Fonts/Supplemental/Arial Black.ttf',
        'C:/Windows/Fonts/ariblk.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']
    for c in cands:
        if os.path.exists(c):
            return c
    return ''
