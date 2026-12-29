#!/usr/bin/env python3
"""moments.json -> final compilation MP4 (ffmpeg, koi API/Remotion nahi).

  python3 studio/tools/build.py <project> [--captions hook|all|off] [--cards] [--format 16:9|9:16] [--height 1080]
  python3 studio/tools/build.py <project> --full-episodes      # Caleb-Top style: poore episodes ek ke baad ek
  python3 studio/tools/build.py <project> --preview            # 480p jaldi wala test

Video ka dhancha (reference channel jaisa, studio/niche/STYLE.md):
  1. COLD OPEN  — hook bites (2-6 s each), fast cuts, 1-2 lafz ke bade captions, ek lafz laal.
  2. TITLE CARD — (optional --cards) video ka title, 1.6 s.
  3. MOMENTS    — original audio/video, hard cuts. --cards = har moment se pehle chhota chapter card.
-> <project>/out/<project>.mp4  +  out/chapters.txt (YouTube description ke timestamps)
"""
import argparse, json, os, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (project_dir, load_transcript, parse_t, ts_short, run, need, duration, font_path, FONTS,  # noqa
                    count_video, save_json)

FPS = 30
EMPH = re.compile(r"(\$?\d[\d,.]*k?|never|zero|worst|insane|crazy|debt|broke|fuck\w*|shit|money|why|what|no|stop|"
                  r"serious|lying|lie|divorce|cheat\w*|hate|love|done|million|thousand)", re.I)


def ass_time(t):
    t = max(0, t)
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def ass_file(path, words, a, b, W, H, big):
    """Caption chunks: 1-2 lafz (hook) / 2-3 lafz (normal), UPPERCASE, white + black outline, ek lafz laal."""
    size = int(H * (0.13 if big else 0.075))
    marg = int(H * (0.14 if big else 0.09))
    out = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 2', '',
           '[V4+ Styles]',
           'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
           'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, '
           'MarginR, MarginV, Encoding',
           f'Style: C,Anton,{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,1,0,1,'
           f'{max(3, size // 14)},{max(1, size // 30)},2,60,60,{marg},1', '',
           '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    ws, inbr = [], False
    for w in words:                      # [laughter] / [music] / [ __ ] jaise tags caption mein nahi
        tok = w['w']
        if tok.startswith('['):
            inbr = True
        skip = inbr or tok.startswith('>>')
        if tok.endswith(']'):
            inbr = False
        if not skip and w['e'] > a and w['s'] < b and re.search(r'\w', tok):
            ws.append(w)
    per = 2 if big else 3
    chunks, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= per or re.search(r'[.?!,]$', w['w']):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    for k, ch in enumerate(chunks):
        s = max(0.0, ch[0]['s'] - a)
        e = min(b - a, (chunks[k + 1][0]['s'] - a) if k + 1 < len(chunks) else ch[-1]['e'] - a + 0.3)
        if e - s < 0.15:
            continue
        toks = [re.sub(r'[{}\\]', '', w['w']).upper() for w in ch]
        ei = next((i for i, t in enumerate(toks) if EMPH.fullmatch(re.sub(r'[^\w$,.]', '', t))), -1)
        if ei < 0 and big:
            ei = max(range(len(toks)), key=lambda i: len(toks[i]))
        txt = ' '.join(('{\\c&H2020E6&}' + t + '{\\c&HFFFFFF&}') if i == ei else t for i, t in enumerate(toks))
        out.append(f'Dialogue: 0,{ass_time(s)},{ass_time(e)},C,,0,0,0,,{{\\fad(40,0)}}{txt}')
    open(path, 'w', encoding='utf8').write('\n'.join(out) + '\n')


def vf_base(W, H, vertical):
    if vertical:
        return f'scale=-2:{H},crop={W}:{H},setsar=1,fps={FPS}'
    return (f'scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,'
            f'setsar=1,fps={FPS}')


ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart']


def render_clip(src, a, b, out, W, H, vertical, ass=None):
    d = b - a
    vf = vf_base(W, H, vertical)
    if ass:
        fd = FONTS.replace('\\', '/').replace(':', '\\:')
        vf += f",ass='{ass.replace(chr(92), '/').replace(':', chr(92) + ':')}':fontsdir='{fd}'"
    af = f'aresample=48000,afade=t=in:st=0:d=0.04,afade=t=out:st={max(0, d - 0.10):.2f}:d=0.10'
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{a:.3f}', '-i', src, '-t', f'{d:.3f}', '-vf', vf, '-af', af,
         *ENC, out])


def card(src, t, text, out, W, H, vertical, secs=1.6, sub=''):
    """Blurred frame + bada text (Pillow) -> chhota clip with silent audio."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    png = out + '.png'
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', '-vf', vf_base(W, H, vertical),
         png])
    im = Image.open(png).convert('RGB').filter(ImageFilter.GaussianBlur(18))
    im = Image.blend(im, Image.new('RGB', im.size, (0, 0, 0)), 0.55)
    dr = ImageDraw.Draw(im)
    fp = font_path()
    words, lines, size = text.upper().split(), [], int(H * 0.11)
    while True:
        f = ImageFont.truetype(fp, size) if fp else ImageFont.load_default()
        lines, cur = [], ''
        for w in words:
            tryl = (cur + ' ' + w).strip()
            if dr.textlength(tryl, font=f) > W * 0.86 and cur:
                lines.append(cur)
                cur = w
            else:
                cur = tryl
        lines.append(cur)
        if len(lines) <= 3 or size < 30:
            break
        size = int(size * 0.85)
    lh = int(size * 1.12)
    y = (H - lh * len(lines)) // 2
    for i, ln in enumerate(lines):
        x = (W - dr.textlength(ln, font=f)) // 2
        col = (230, 32, 32) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255)
        dr.text((x, y + i * lh), ln, font=f, fill=col, stroke_width=max(2, size // 18), stroke_fill=(0, 0, 0))
    if sub:
        fs = ImageFont.truetype(fp, int(size * 0.55)) if fp else f
        dr.text(((W - dr.textlength(sub, font=fs)) // 2, y - int(size * 0.75)), sub, font=fs, fill=(255, 210, 0),
                stroke_width=max(2, size // 22), stroke_fill=(0, 0, 0))
    im.save(png)
    run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', png, '-f', 'lavfi', '-i',
         'anullsrc=channel_layout=stereo:sample_rate=48000', '-t', f'{secs}', '-vf',
         f"fps={FPS},fade=t=in:st=0:d=0.15,fade=t=out:st={secs - 0.15}:d=0.15,format=yuv420p", *ENC, '-shortest', out])
    os.remove(png)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--captions', choices=['hook', 'all', 'off'], default='hook')
    ap.add_argument('--cards', action='store_true', help='title card + har moment se pehle chapter card')
    ap.add_argument('--format', choices=['16:9', '9:16'], default='16:9')
    ap.add_argument('--height', type=int, default=1080)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--full-episodes', action='store_true')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out')
    a = ap.parse_args()
    need('ffmpeg')
    pdir = project_dir(a.project)
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in json.load(open(os.path.join(pdir, 'sources.json')))}
    H = 480 if a.preview else a.height
    vertical = a.format == '9:16'
    W = (H * 9 // 16) if vertical else (H * 16 // 9)
    W -= W % 2

    if a.full_episodes:
        m = {'title': a.project, 'hook': [],
             'moments': [{'src': k, 'start': 0, 'end': duration(v), 'title': k} for k, v in srcs.items()]}
    else:
        mp = os.path.join(pdir, 'moments.json')
        if not os.path.exists(mp):
            sys.exit('❌ moments.json nahi. Pehle: moments.py scan + (Claude picks) ya moments.py auto')
        m = json.load(open(mp, encoding='utf8'))

    tmp = tempfile.mkdtemp(prefix='pm_', dir=os.path.join(pdir, 'out'))
    jobs, order = [], []          # (kind, args)

    def add(kind, *args):
        p = os.path.join(tmp, f'{len(order):03d}.mp4')
        order.append(p)
        jobs.append((kind, p, args))

    for x in m.get('hook', []):
        add('clip', x['src'], parse_t(x['start']), parse_t(x['end']), a.captions != 'off', True)
    if a.cards and m.get('title'):
        first = (m.get('moments') or [{}])[0]
        add('card', first.get('src'), parse_t(first.get('start', 0)) + 3, m['title'], 1.8, '')
    marks, t_acc = [], 0.0
    for k, x in enumerate(m.get('moments', [])):
        marks.append((len(order), x.get('title') or f'Moment {k + 1}'))
        if a.cards and x.get('title'):
            add('card', x['src'], parse_t(x['start']) + 1, x['title'], 1.4, f'#{k + 1}')
        # "skip": [["10:30", "10:35"]] = moment ke andar se ye hisse kaat do (third-party cutaway, ad, dead air)
        pieces, cur = [], parse_t(x['start'])
        for sa, sb in sorted((parse_t(p), parse_t(q)) for p, q in x.get('skip', [])):
            if sa > cur:
                pieces.append((cur, sa))
            cur = max(cur, sb)
        if parse_t(x['end']) > cur:
            pieces.append((cur, parse_t(x['end'])))
        for s_, e_ in pieces:
            if e_ - s_ >= 0.5:
                add('clip', x['src'], s_, e_, a.captions == 'all', False)

    def do(job):
        kind, p, args = job
        if kind == 'clip':
            src, s, e, caps, big = args
            ass = None
            if caps:
                t = load_transcript(src)
                if t:
                    ass = p + '.ass'
                    ass_file(ass, [w for seg in t['segments'] for w in seg['words']], s, e, W, H, big)
            render_clip(srcs[src], s, e, p, W, H, vertical, ass)
        else:
            src, at, text, secs, sub = args
            card(srcs[src], at, text, p, W, H, vertical, secs, sub)
        return p

    print(f'🎬 rendering {len(jobs)} parts at {W}x{H} ...', flush=True)
    with ThreadPoolExecutor(max(1, a.jobs)) as ex:
        for i, _ in enumerate(ex.map(do, jobs), 1):
            print(f'   {i}/{len(jobs)}', end='\r', flush=True)
    print()
    lst = os.path.join(tmp, 'list.txt')
    with open(lst, 'w') as f:
        for p in order:
            f.write(f"file '{p}'\n")
    joined = os.path.join(tmp, 'joined.mp4')
    run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', joined])
    name = a.out or (a.project + ('_preview' if a.preview else '') + ('_vertical' if vertical else ''))
    final = os.path.join(pdir, 'out', name + '.mp4')
    print('🔊 loudness -14 LUFS ...', flush=True)
    run(['ffmpeg', '-y', '-v', 'error', '-i', joined, '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', final])
    # chapters for YouTube description
    starts, acc = [], 0.0
    for p in order:
        starts.append(acc)
        acc += duration(p)
    lines = ['0:00 Intro'] + [f'{ts_short(starts[i])} {title}' for i, title in marks]
    open(os.path.join(pdir, 'out', 'chapters.txt'), 'w', encoding='utf8').write('\n'.join(lines) + '\n')
    shutil.rmtree(tmp, ignore_errors=True)
    total = duration(final)
    print(f'✅ {os.path.relpath(final)}  ({ts_short(total)})  + out/chapters.txt')
    if not a.preview:
        count_video(total, 'long' if a.full_episodes else 'moments')


if __name__ == '__main__':
    main()
