#!/usr/bin/env python3
"""Episode download — saare jaiz tareeqe, ek ke baad ek, khud (student sirf tab jab login / flag chahiye).

  python3 studio/tools/download.py <project> <url|id> [--q 720] [--browser chrome|firefox|safari|edge|brave|ego]
  python3 studio/tools/download.py test <url|id>          # har tareeqa dry-run (kuch download nahi) -> kaun sa chalta hai

Tarteeb (fetch.py bhi yahi use karta hai):
  0. src/<id>.mp4 pehle se ho -> skip (student khud file rakh sakta hai)
  1. yt-dlp normal (retry + sleep)
  2. yt-dlp doosre YouTube player clients (web_embedded / mweb)
  3. kam quality (480p, 360p)
  4. browser login (COOKIES_BROWSER=chrome/firefox/safari/edge/brave, studio/config.env ya --browser)  — SPARE account
  5. EGO Lite login (COOKIES_BROWSER=ego) — student EGO Lite mein spare account se YouTube login + cookie flag khud on kare
  6. Apify (APIFY_TOKEN=student ka APNA token, studio/config.env) — optional, student ke credits
  7. archive.org par wohi video (agar kisi ne upload ki ho)
  8. sab fail -> student file khud src/<id>.mp4 mein rakhe
YouTube ka bot-check tora nahi jata (koi PO-token generator / proxy / captcha solver nahi). Login sirf student ki marzi se.
"""
import glob, json, os, re, subprocess, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import config, project_dir, ytdlp, vid_id  # noqa: E402

BROWSERS = ('chrome', 'firefox', 'safari', 'edge', 'brave', 'chromium', 'opera', 'vivaldi')
COOKIE_FILE = os.path.expanduser('~/.pm-studio/yt_cookies.txt')   # repo se bahar, sirf is PC par, kaam ke baad delete
BOT = re.compile(r"Sign in to confirm|not a bot|HTTP Error 429|confirm you.re not|login required|LOGIN_REQUIRED", re.I)

WARN_SPARE = ('⚠️  Sirf SPARE (alag) Google account se login karo — apna main account KABHI nahi. '
              'Bohat zyada downloads par YouTube us account ko rok sakta hai.')


def _found(pdir, vid):
    return [p for p in glob.glob(os.path.join(pdir, 'src', f'{vid}.*'))
            if not p.endswith(('.part', '.ytdl', '.json', '.temp')) and os.path.getsize(p) > 100_000]


def _fmt(q):
    return f'bv*[height<={q}][ext=mp4]+ba[ext=m4a]/bv*[height<={q}]+ba/b[height<={q}]/b'


def _ytdlp(vid, out, q, extra, simulate=False):
    cmd = ytdlp() + ['-f', _fmt(q), '--merge-output-format', 'mp4', '--no-playlist', '--no-warnings',
                     '--retries', '5', '--fragment-retries', '10', '--retry-sleep', 'exp=1:20',
                     '--sleep-requests', '1', '--concurrent-fragments', '4']
    cmd += extra
    if simulate:
        cmd += ['--simulate', '--quiet', '--print', 'OK %(height)sp %(title).60s']
    else:
        cmd += ['-o', out]
    cmd.append(f'https://www.youtube.com/watch?v={vid}')
    p = subprocess.run(cmd, capture_output=simulate, text=True)
    if simulate:
        return p.returncode == 0 and 'OK' in (p.stdout or ''), ((p.stdout or '') + (p.stderr or '')).strip()[-300:]
    return p.returncode == 0, ''


def _ego_cookies():
    """EGO Lite (student ka logged-in browser) se YouTube cookies -> COOKIE_FILE. Flag off ho to saaf error."""
    import ego
    r = ego.run_js(r"""
await page.goto('https://www.youtube.com/');
const {cookies} = await page.cdp('Network.getCookies', {urls: ['https://www.youtube.com/', 'https://accounts.google.com/', 'https://www.google.com/']});
const loggedIn = await page.evaluate(() => !!(window.ytcfg && ytcfg.get && ytcfg.get('LOGGED_IN')));
OUT = {loggedIn, cookies};
""", timeout=120)
    if not r.get('loggedIn'):
        raise RuntimeError('EGO Lite mein YouTube login nahi hai (spare account se youtube.com par sign in karo)')
    os.makedirs(os.path.dirname(COOKIE_FILE), exist_ok=True)
    with open(COOKIE_FILE, 'w') as f:
        f.write('# Netscape HTTP Cookie File\n')
        for c in r['cookies']:
            d = c['domain']
            f.write('\t'.join([d, 'TRUE' if d.startswith('.') else 'FALSE', c.get('path', '/'),
                               'TRUE' if c.get('secure') else 'FALSE',
                               str(int(c['expires'])) if c.get('expires', 0) > 0 else '0', c['name'], c['value']]) + '\n')
    os.chmod(COOKIE_FILE, 0o600)
    return COOKIE_FILE


def _drop_cookies():
    try:
        os.remove(COOKIE_FILE)
    except OSError:
        pass


def _http_get(url, dest=None, data=None, timeout=60):
    req = urllib.request.Request(url, data=data, headers={'user-agent': 'podcast-studio/1',
                                                          **({'content-type': 'application/json'} if data else {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        if not dest:
            return json.load(r)
        with open(dest, 'wb') as f:
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                f.write(b)
    return dest


def _apify(vid, dest, q, token):
    actor = 'streamers~youtube-video-downloader'
    api = f'https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items?token={urllib.parse.quote(token)}'
    body = json.dumps({'videos': [{'url': f'https://www.youtube.com/watch?v={vid}'}],
                       'preferredQuality': f'{q}p', 'preferredFormat': 'mp4', 'storeInKVStore': True}).encode()
    items = _http_get(api, data=body, timeout=1800)
    for it in items if isinstance(items, list) else []:
        u = isinstance(it, dict) and it.get('downloadedFileUrl')
        if u:
            _http_get(f'{u}?token={urllib.parse.quote(token)}', dest, timeout=3600)
            return True
    return False


def _archive(vid, dest, simulate=False):
    """archive.org: pehle seedha 'youtube-<id>' (YouTube mirror uploads ka aam naam), phir search."""
    ids = [f'youtube-{vid}']
    try:
        q = urllib.parse.quote(f'"{vid}" AND mediatype:movies')
        res = _http_get(f'https://archive.org/advancedsearch.php?q={q}&fl[]=identifier&fl[]=title&rows=10&output=json', timeout=30)
        ids += [d['identifier'] for d in res.get('response', {}).get('docs', [])
                if vid in d['identifier'] + str(d.get('title', ''))]
    except Exception:
        pass
    for ident in dict.fromkeys(ids):
        try:
            meta = _http_get(f'https://archive.org/metadata/{ident}', timeout=30)
        except Exception:
            continue
        files = [f for f in meta.get('files', []) if f.get('name', '').lower().endswith(('.mp4', '.mkv', '.webm'))]
        if not files:
            continue
        f = max([x for x in files if x['name'].lower().endswith('.mp4')] or files, key=lambda x: int(x.get('size', 0) or 0))
        url = f'https://archive.org/download/{ident}/{urllib.parse.quote(f["name"])}'
        if simulate:
            return True, url
        _http_get(url, dest, timeout=7200)
        return True, url
    return False, 'archive.org par nahi mili'


def methods(cfg, browser, q):
    """(naam, kind, extra) — tarteeb se."""
    m = [('1 yt-dlp normal', 'ytdlp', [], q),
         ('2 player client web_embedded', 'ytdlp', ['--extractor-args', 'youtube:player_client=web_embedded'], q),
         ('2b player client mweb', 'ytdlp', ['--extractor-args', 'youtube:player_client=mweb'], q),
         ('3 kam quality 480p', 'ytdlp', [], min(q, 480)),
         ('3b kam quality 360p', 'ytdlp', [], min(q, 360))]
    b = (browser or cfg.get('COOKIES_BROWSER', '')).strip().lower()
    if b in BROWSERS:
        m.append((f'4 browser login ({b})', 'ytdlp', ['--cookies-from-browser', b], q))
    if b == 'ego':
        m.append(('5 EGO Lite login', 'ego', [], q))
    if cfg.get('APIFY_TOKEN', '').strip():
        m.append(('6 Apify (student ka token)', 'apify', [], q))
    m.append(('7 archive.org', 'archive', [], q))
    return m


def download(pdir, vid, q=720, browser=None):
    have = _found(pdir, vid)
    if have:
        print(f'✓ already downloaded {os.path.basename(have[0])}')
        return have[0]
    os.makedirs(os.path.join(pdir, 'src'), exist_ok=True)
    out = os.path.join(pdir, 'src', f'{vid}.%(ext)s')
    dest = os.path.join(pdir, 'src', f'{vid}.mp4')
    cfg = config()
    for name, kind, extra, qq in methods(cfg, browser, q):
        print(f'📥 [{name}] {vid} ...', flush=True)
        try:
            if kind == 'ytdlp':
                ok, _ = _ytdlp(vid, out, qq, extra)
            elif kind == 'ego':
                print('   ' + WARN_SPARE)
                ok, _ = _ytdlp(vid, out, qq, ['--cookies', _ego_cookies()])
            elif kind == 'apify':
                ok = _apify(vid, dest, qq, cfg['APIFY_TOKEN'].strip())
            else:
                ok, _ = _archive(vid, dest)
        except Exception as e:
            print(f'   ✗ {str(e)[:200]}')
            ok = False
        finally:
            if kind == 'ego':
                _drop_cookies()
        have = _found(pdir, vid)
        if ok and have:
            print(f'✅ [{name}] {os.path.basename(have[0])}')
            return have[0]
        print(f'   ✗ [{name}] nahi chala', flush=True)
        time.sleep(3)
    b = (browser or cfg.get('COOKIES_BROWSER', '')).strip().lower()
    print(f'\n❌ {vid}: koi tareeqa nahi chala.')
    if not b:
        print('   ➜ Agla qadam (student se poocho): SPARE Google account se apne browser mein youtube.com login karo,\n'
              '     phir studio/config.env mein COOKIES_BROWSER=chrome (Mac: chrome/safari/edge, Windows: firefox)\n'
              '     — ya EGO Lite: COOKIES_BROWSER=ego (EGO mein login + ego://flags/#allow-ego-node-cdp-cookie-reads khud on).\n'
              '   ' + WARN_SPARE)
    print(f'   ➜ Ya student episode ki mp4 khud yahan rakhe: {dest}   (phir wahi command dobara)')
    sys.exit(2)


def test(vid, browser=None, q=720):
    cfg = config()
    print(f'🔎 {vid}: har tareeqa dry-run (download nahi)')
    for name, kind, extra, qq in methods(cfg, browser, q):
        try:
            if kind == 'ytdlp':
                ok, msg = _ytdlp(vid, '', qq, extra, simulate=True)
            elif kind == 'ego':
                ok, msg = _ytdlp(vid, '', qq, ['--cookies', _ego_cookies()], simulate=True)
            elif kind == 'apify':
                ok, msg = None, 'token hai (dry-run nahi — credits lagte hain)'
            else:
                ok, msg = _archive(vid, '', simulate=True)
        except Exception as e:
            ok, msg = False, str(e)[:200]
        finally:
            if kind == 'ego':
                _drop_cookies()
        tag = '✅' if ok else ('·' if ok is None else '✗')
        print(f'  {tag} {name}: {msg.splitlines()[-1] if msg else ""}')


def main():
    a = sys.argv[1:]
    br = a[a.index('--browser') + 1] if '--browser' in a else None
    q = int(a[a.index('--q') + 1]) if '--q' in a else 720
    pos = [x for i, x in enumerate(a) if not x.startswith('--') and (i == 0 or a[i - 1] not in ('--browser', '--q'))]
    if len(pos) == 2 and pos[0] == 'test':
        return test(vid_id(pos[1]), br, q)
    if len(pos) != 2:
        sys.exit(__doc__)
    download(project_dir(pos[0]), vid_id(pos[1]), q, br)


if __name__ == '__main__':
    main()
