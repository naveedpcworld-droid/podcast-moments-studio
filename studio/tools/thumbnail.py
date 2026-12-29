#!/usr/bin/env python3
"""Thumbnails — ChatGPT se (student ka apna ChatGPT account, `thumbnail-gpt/` tool). 10 crazy templates, har ek par STARRED slang.
Poster: studio/templates/THUMB-STYLES.jpg

  python3 studio/tools/thumbnail.py <project> frames [--at 12:10 1:08:55]   # chehron wale frames -> out/thumb/sheet.jpg (KHUD dekho)
  python3 studio/tools/thumbnail.py <project> lines                         # transcript ki ASLI gaaliyan + slang bank -> slang_lines.txt
  python3 studio/tools/thumbnail.py <project> make --style T05 --ref f03 --ref f11 --text "SHUT THE F*CK UP!" [--red F*CK]
          [--prop "credit card bills"] [--label "FINANCIAL AUDIT"]     # ChatGPT -> out/thumb/thumb_N_<style>.jpg (1920x1080)
  python3 studio/tools/thumbnail.py <project> fix "make the text bigger, spell F*CK exactly"   # usi chat mein correction
  python3 studio/tools/thumbnail.py styles                                  # 10 templates
  ... make --channel @matanevenoff   # HAR CHANNEL ALAG: us channel ka profile (studio/niche/styles/<handle>.md) +
                                       uska apna top thumbnail style reference ke taur par ChatGPT ko

--style na do to random (pichle 3 chhod kar). --text na do to slang_lines.txt ki pehli asli gaali, warna slang bank.
HARD: text par hamesha STARRED slang (F*CK, B*TCH, SH*T) — normal text nahi. Nasli / mazhabi slurs kabhi nahi.
Pehli dafa: `cd thumbnail-gpt && npm install && node open.js` -> us khuli window mein ChatGPT login (student ka apna).
"""
import argparse, glob, json, os, random, socket, subprocess, sys, time

os.environ.setdefault('OPENCV_LOG_LEVEL', 'ERROR')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, STUDIO, project_dir, parse_t, run, need, load_transcript, ts_short  # noqa: E402
import slang  # noqa: E402
import channel_style  # noqa: E402

TOOL = os.path.join(ROOT, 'thumbnail-gpt')
YUNET = 'https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx'

BASE = ('Please generate an image for me: a viral YouTube thumbnail, landscape 16:9 (1792x1024), for a podcast '
        '"best moments" compilation. Use the attached real photos of the people. Keep every person\'s real face, identity, '
        'skin tone, hair, glasses and clothing EXACTLY the same (do not replace, beautify or change gender/age) — but upscale '
        'and retouch them: ultra sharp, high detail skin texture, dramatic lighting, photorealistic (not cartoon). ')
TAIL = ('Spell every word EXACTLY as written, including the asterisks (*) — they are part of the text. Heavy condensed '
        'sans-serif font like Impact/Anton, thick black outline, huge and readable on a phone. No other text, no logos, '
        'no watermarks, no channel names.')

STYLES = {
    'T01': ('Fire Roast', 'Layout: the person in photo 1 on the LEFT with an angry, disgusted face, the person in photo 2 on the RIGHT '
            'with a smug or guilty look, faces very large. Background: dark room on FIRE, orange flames and flying sparks, '
            'a few burning dollar bills. Bottom third: the text "{T}" in giant letters, white, with the word "{R}" in bright red.'),
    'T02': ('Red Arrow Shock', 'Layout: the person in photo 2 large on the right, shocked open mouth; the person in photo 1 smaller '
            'on the left, facepalming. A thick bright red hand-drawn circle around {PROP} and a big red arrow pointing at it. '
            'Top-left: the text "{T}" in bright yellow letters, the word "{R}" in red. Saturated, high contrast.'),
    'T03': ('Versus Crack', 'Layout: hard split screen — photo 1 person LEFT, photo 2 person RIGHT, separated by a glowing jagged '
            'lightning crack down the middle, both staring at each other angrily. Center: a tilted red box with the text "{T}" in '
            'white letters, the word "{R}" in yellow.'),
    'T04': ('Quote Bomb', 'Layout: the person in photo 2 as an extreme close-up filling the right 60% (furious or crying). Left 40% is '
            'pitch black with a giant quote in white: “{T}” with the word "{R}" in red, oversized quotation marks. The person in '
            'photo 1 in a small round inset bottom-left with a red border, judging face.'),
    'T05': ('Censor Bar', 'Layout: the person in photo 1 shouting with a pointing finger toward the person in photo 2 who leans back '
            'in shock. The text "{T}" across the top in white; the word "{R}" printed on a slanted red tape / censor-bar sticker '
            'with black glitch lines. Gritty, VHS glitch accents on the edges.'),
    'T06': ('Comic Explosion', 'Layout: the person in photo 2 center-right, mouth open mid-yell; behind their head a huge comic-book '
            'explosion burst (yellow/red, jagged) containing the text "{R}!" like a sound effect. The person in photo 1 on the '
            'left giving a deadpan side-eye. Bottom: the full text "{T}" in white with black outline.'),
    'T07': ('Money Disaster', 'Layout: both people (photo 1 left, photo 2 right) with {PROP} — credit cards cut in half, falling bills, '
            'a receipt longer than their arm. Background dark green with money raining. Big text "{T}" in white with the word '
            '"{R}" in red, plus a red "$" sticker. Over-the-top, chaotic.'),
    'T08': ('Disgust Zoom', 'Layout: ONE extreme zoom of the person in photo 1 — disgusted, eyebrow raised, face filling 70% of the frame '
            'from the left, red rim light. Right side: the text "{T}" stacked on 2-3 lines, yellow and white, the word "{R}" in red. '
            'Tiny cut-out of the person in photo 2 in the bottom-right corner looking guilty.'),
    'T09': ('Triple Panel', 'Layout: three vertical panels with thin white borders — panel 1 the person in photo 1 (angry), panel 2 '
            'the person in photo 2 (shocked), panel 3 a close-up of {PROP}. '
            'Across the bottom a thick black bar with the text "{T}", the word "{R}" in red.'),
    'T10': ('Breaking Banner', 'Layout: both people (photo 1 left, photo 2 right) under dramatic red and blue lighting, as if on live TV. '
            'At the bottom a bold red breaking-news style banner with the word "LIVE" in a small white box and the text "{T}" in '
            'white, the word "{R}" in yellow. Slight motion blur and lens flare.'),
}


# ---------------------------------------------------------------- faces / frames
def _yunet():
    import urllib.request
    p = os.path.join(STUDIO, 'templates', '.models', 'yunet.onnx')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(YUNET, p + '.part')
        os.replace(p + '.part', p)
    return p


def faces(path):
    try:
        import cv2
        a = cv2.imread(path)
        det = cv2.FaceDetectorYN.create(_yunet(), '', (a.shape[1], a.shape[0]), 0.75)
        _, fs = det.detect(a)
        return [tuple(int(v) for v in f[:4]) for f in (fs if fs is not None else []) if f[3] > a.shape[0] / 10]
    except Exception:
        return []


def sharp(path):
    try:
        import cv2
        return float(cv2.Laplacian(cv2.imread(path, 0), cv2.CV_64F).var())
    except Exception:
        return 0.0


def cmd_frames(pdir, srcs, at=None, n=24):
    from PIL import Image, ImageDraw
    out = os.path.join(pdir, 'out', 'thumb', 'frames')
    os.makedirs(out, exist_ok=True)
    for f in glob.glob(os.path.join(out, 'f*.jpg')):
        os.remove(f)
    mp = os.path.join(pdir, 'moments.json')
    m = json.load(open(mp, encoding='utf8')) if os.path.exists(mp) else {}
    cand = []
    if at:
        sid = next(iter(srcs))
        cand = [(sid, parse_t(t) + d) for t in at for d in (0, 0.7, 1.4)]
    else:
        for x in (m.get('hook') or []) + (m.get('moments') or []):
            s, e = parse_t(x['start']), parse_t(x['end'])
            cand += [(x['src'], s + (e - s) * f) for f in (0.15, 0.4, 0.65, 0.9)]
    scored = []
    for i, (sid, t) in enumerate(cand[:90]):
        p = os.path.join(out, f'_c{i}.jpg')
        run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', srcs[sid], '-frames:v', '1', '-q:v', '2', p])
        fs = faces(p)
        if fs:
            big = max(f[2] * f[3] for f in fs)
            scored.append((big * (sharp(p) ** 0.3) / (len(fs) ** 0.3), p, sid, t, len(fs)))
        else:
            os.remove(p)
    scored.sort(reverse=True)
    tiles = []
    for k, (_, p, sid, t, nf) in enumerate(scored[:n], 1):
        dst = os.path.join(out, f'f{k:02d}.jpg')
        os.replace(p, dst)
        tiles.append((dst, f'f{k:02d}  {ts_short(t)}  {nf} face'))
    for p in glob.glob(os.path.join(out, '_c*.jpg')):
        os.remove(p)
    if not tiles:
        sys.exit('❌ chehre wale frames nahi mile — --at 12:10 ... do')
    cols, tw = 6, 320
    th = int(tw * 9 / 16)
    sheet = Image.new('RGB', (cols * tw, ((len(tiles) + cols - 1) // cols) * th), 'black')
    for i, (p, lab) in enumerate(tiles):
        im = Image.open(p).convert('RGB').resize((tw, th))
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, tw, 22), fill='black')
        d.text((4, 4), lab, fill='yellow')
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sp = os.path.join(pdir, 'out', 'thumb', 'sheet.jpg')
    sheet.save(sp, quality=88)
    print(f'{len(tiles)} frames -> out/thumb/frames/fNN.jpg\nLOOK: {os.path.relpath(sp)}  '
          f'(host ka gusse/disgust wala + guest ka shock/guilty wala chuno)')


def cmd_lines(pdir, srcs, quiet=False):
    """Transcript (Whisper cache, warna YouTube words) ki asli gaali wali lines -> starred."""
    found = []
    for f in sorted(glob.glob(os.path.join(pdir, 'cache', 'w_*.json'))):
        ws = json.load(open(f, encoding='utf8'))
        for i, w in enumerate(ws):
            if slang.star(w['w']):
                seg = ' '.join(x['w'] for x in ws[max(0, i - 4):i + 3])
                found.append(slang.star_text(seg).upper())
    for sid in srcs:
        for s in (load_transcript(sid) or {}).get('segments', []):
            st = slang.star_text(s['text'].replace('>>', ''))
            if '*' in st and len(s['text'].split()) <= 12:
                found.append(' '.join(st.upper().split()))
    seen, real = set(), []
    for x in found:
        if x not in seen:
            seen.add(x)
            real.append(x)
    bank = slang.pick(n=20)
    p = os.path.join(pdir, 'out', 'thumb', 'slang_lines.txt')
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf8').write('# ASLI (transcript se) — 2-6 lafz tak chhota karo\n' + '\n'.join(real[:40]) +
                                        '\n\n# SLANG BANK (random)\n' + '\n'.join(bank) + '\n')
    if not quiet:
        print(f'{len(real)} asli lines + {len(bank)} bank -> {os.path.relpath(p)}')
        for x in (real[:8] or bank[:8]):
            print('  ', x)
    return real, bank


# ---------------------------------------------------------------- ChatGPT tool
def _port():
    try:
        return json.load(open(os.path.join(TOOL, 'config.json'))).get('port', 9334)
    except Exception:
        return 9334


def holder_up():
    s = socket.socket()
    s.settimeout(1)
    try:
        s.connect(('127.0.0.1', _port()))
        return True
    except OSError:
        return False
    finally:
        s.close()


def ensure_holder():
    import shutil
    if not os.path.isdir(os.path.join(TOOL, 'node_modules')):
        print('installing thumbnail tool (npm install) ...', flush=True)
        npm = shutil.which('npm') or shutil.which('npm.cmd') or 'npm'
        subprocess.run([npm, 'install', '--silent'], cwd=TOOL, check=True)
    if holder_up():
        return
    print('ChatGPT window khol raha hun (thumbnail-gpt/open.js) — pehli dafa us mein ChatGPT login karo ...', flush=True)
    kw = dict(creationflags=0x00000008 | 0x00000200) if os.name == 'nt' else dict(start_new_session=True)
    subprocess.Popen(['node', 'open.js'], cwd=TOOL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    for _ in range(40):
        time.sleep(1)
        if holder_up():
            time.sleep(4)
            return
    sys.exit('ChatGPT window nahi khuli. Chalao: cd thumbnail-gpt && node open.js  (ek dafa login)')


def run_tool(script, args_):
    r = subprocess.run(['node', script, *args_], cwd=TOOL, capture_output=True, text=True, timeout=900)
    lines = [l for l in r.stdout.splitlines() if l.startswith(('SAVED', 'NOIMG', 'ERR'))]
    saved = [l[6:].strip() for l in lines if l.startswith('SAVED') and not l.strip().endswith('_2k.jpg')]
    if not saved:
        sys.exit('no image: ' + ' | '.join(lines or [r.stdout[-300:], r.stderr[-300:]]))
    return saved[0] if os.path.isabs(saved[0]) else os.path.join(TOOL, saved[0])


def finish(src_png, pdir, style):
    from PIL import Image, ImageOps
    out = os.path.join(pdir, 'out', 'thumb')
    n = len(glob.glob(os.path.join(out, 'thumb_*.jpg'))) + 1
    p = os.path.join(out, f'thumb_{n}_{style}.jpg')
    ImageOps.fit(Image.open(src_png).convert('RGB'), (1920, 1080), Image.LANCZOS).save(p, quality=93)
    return p


def build_prompt(style, text, red, prop, label):
    name, body = STYLES[style]
    lab = f' Small kicker label at the very top: "{label.upper()}" in a white box.' if label else ''
    return BASE + body.format(T=text.upper(), R=red.upper(),
                              PROP=prop or 'the most shocking object in the scene') + lab + ' ' + TAIL


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project', nargs='?')
    ap.add_argument('cmd', nargs='?', default='make')
    ap.add_argument('note', nargs='?')
    ap.add_argument('--style')
    ap.add_argument('--ref', action='append', default=[])
    ap.add_argument('--text')
    ap.add_argument('--red')
    ap.add_argument('--prop', default='')
    ap.add_argument('--label', default='')
    ap.add_argument('--channel', help='@handle: us channel ka APNA thumbnail style (profile + top thumbnail reference)')
    ap.add_argument('--at', nargs='+')
    ap.add_argument('--dry', action='store_true', help='sirf prompt dikhao')
    a = ap.parse_args()
    if a.project == 'styles' or a.cmd == 'styles':
        for k, (n, b) in STYLES.items():
            print(f'{k}  {n}')
        return
    if not a.project:
        sys.exit(__doc__)
    need('ffmpeg')
    pdir = project_dir(a.project)
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in json.load(open(os.path.join(pdir, 'sources.json')))}
    os.makedirs(os.path.join(pdir, 'out', 'thumb'), exist_ok=True)
    if a.cmd == 'frames':
        return cmd_frames(pdir, srcs, a.at)
    if a.cmd == 'lines':
        return cmd_lines(pdir, srcs)
    if a.cmd == 'fix':
        ensure_holder()
        print('usi ChatGPT chat mein correction bhej raha hun ...', flush=True)
        print('SAVED', finish(run_tool('thumb.js', ['--change', a.note]), pdir, 'fix'))
        return
    used_p = os.path.join(pdir, 'out', 'thumb', '.used_styles')
    used = open(used_p).read().split() if os.path.exists(used_p) else []
    style = (a.style or random.SystemRandom().choice([k for k in STYLES if k not in used[-3:]])).upper()
    if style not in STYLES:
        sys.exit(f'❌ style {style} nahi. python3 studio/tools/thumbnail.py styles')
    text = a.text
    if not text:
        real, bank = cmd_lines(pdir, srcs, quiet=True)
        short = [x for x in real if 2 <= len(x.split()) <= 6]
        text = (short or bank)[0]
    if '*' not in text:
        text = slang.star_text(text)
        if '*' not in text:
            sys.exit('❌ HARD rule: text mein starred slang chahiye (jaise "SHUT THE F*CK UP!"). slang_lines.txt dekho.')
    red = a.red or next((w.strip('!?.,"“”') for w in text.split() if '*' in w), text.split()[-1])
    refs = []
    for r in a.ref:
        cand = [r, os.path.join(pdir, 'out', 'thumb', 'frames', r if r.endswith('.jpg') else r + '.jpg')]
        p = next((c for c in cand if os.path.exists(c)), None)
        if not p:
            sys.exit(f'❌ ref {r} nahi mila (pehle: thumbnail.py {a.project} frames)')
        refs.append(os.path.abspath(p))
    if not refs:
        sys.exit('❌ --ref f03 --ref f11 do (frames sheet se: pehla = host, doosra = guest)')
    pr = build_prompt(style, text, red, a.prop, a.label)
    if a.channel:
        notes = channel_style.prompt_notes(a.channel)
        ref = channel_style.style_ref(a.channel)
        if not ref:
            try:
                channel_style.build(a.channel)          # us channel ke thumbnails (style reference) download
                ref = channel_style.style_ref(a.channel)
            except SystemExit as e:
                print(e)
        if not notes and not ref:
            print(f'⚠️  {a.channel} ka style profile nahi — pehle: python3 studio/tools/channel_style.py {a.channel} '
                  f'(phir profile likho). Abhi template akela use ho raha hai.')
        if ref:
            refs.append(os.path.abspath(ref))
            pr = pr.replace('Use the attached real photos of the people.',
                            f'Photos 1-{len(refs) - 1} are the real people. The LAST attached image is only a STYLE '
                            "REFERENCE from this podcast channel's own thumbnails: copy its overall look (colors, lighting, "
                            'layout feel, typography style) but NOT its people or its text.')
        if notes:
            pr = pr.replace(TAIL, 'Channel style: ' + notes + ' ' + TAIL)
    open(os.path.join(pdir, 'out', 'thumb', 'last_prompt.txt'), 'w', encoding='utf8').write(pr)
    print(f'style {style} {STYLES[style][0]} | text "{text}" | red "{red}"')
    if a.dry:
        print(pr)
        return
    ensure_holder()
    tmp = os.path.join(pdir, 'out', 'thumb', f'raw_{int(time.time())}.png')
    print('ChatGPT bana raha hai (1-3 min) ...', flush=True)
    path = run_tool('gen_one.js', sum([['--ref', r] for r in refs], []) + ['--out', tmp, pr])
    out = finish(path, pdir, style)
    open(used_p, 'a').write(style + '\n')
    print('SAVED', out)


if __name__ == '__main__':
    main()
