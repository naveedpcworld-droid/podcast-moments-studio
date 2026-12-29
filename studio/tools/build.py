#!/usr/bin/env python3
"""moments.json -> final compilation MP4 (ffmpeg; koi API key / Remotion nahi).

  python3 studio/tools/build.py <project> --template P03 [--preview] [--height 1080]
  python3 studio/tools/build.py <project> --template P08              # Shorts 9:16
  python3 studio/tools/build.py <project> --full-episodes             # Caleb-Top style: poore episodes
  overrides: --captions off|hook|all  --cap-style anton|karaoke|box|clean  --no-opening  --format 9:16  --limit 3

Templates (studio/tools/templates.py, poster studio/templates/EDIT-TEMPLATES.jpg):
  P01 Raw · P02 Highlights+Chapters · P03 Slang Pop · P04 Countdown · P05 Karaoke · P06 Bleep Safe ·
  P07 Lower Third · P08 Shorts · P09 Clean Doc · P10 Fast Flash
Gaaliyan: YouTube captions "[ __ ]" dete hain, is liye captioned clips par local Whisper (faster-whisper, free) asli lafz
nikalta hai -> screen par STARRED (F*CK, B*TCH). Whisper na ho to "#$%!" dikhta hai.
-> <project>/out/<project>[_P03].mp4 + out/chapters.txt
"""
import argparse, json, os, random, re, shutil, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (project_dir, load_transcript, parse_t, ts_short, run, need, duration, font_path, FONTS,  # noqa
                    count_video, save_json)
import slang  # noqa: E402
import templates  # noqa: E402

FPS = 30
EMPH = re.compile(r"(\$?\d[\d,.]*k?|never|zero|worst|insane|crazy|debt|broke|money|why|what|no|stop|serious|lying|lie|"
                  r"divorce|cheat\w*|hate|love|done|million|thousand|fat|wrong)", re.I)
RED, YEL, WHT = '&H2020E6&', '&H00D4FF&', '&HFFFFFF&'
POP_TAIL = {'off', 'up', 'you', 'yourself', 'that', 'this', 'me', 'out', 'him', 'her', 'it'}
ENC = ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-r', str(FPS),
       '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart']
_WHISPER = {}


# ---------------------------------------------------------------- words (real swears via local Whisper)
def clip_words(pdir, sid, media, a, b, lang, use_whisper=True):
    """[{'s','e','w'}] for a..b (source seconds). Whisper result cached in <project>/cache/."""
    cp = os.path.join(pdir, 'cache', f'w_{sid}_{a:.2f}_{b:.2f}.json')
    if os.path.exists(cp):
        return json.load(open(cp, encoding='utf8'))
    words = None
    if use_whisper:
        try:
            from faster_whisper import WhisperModel
            if 'm' not in _WHISPER:
                print('   (Whisper model load — pehli dafa ~150 MB download)', flush=True)
                _WHISPER['m'] = WhisperModel(os.environ.get('PM_WHISPER', 'base'), device='cpu', compute_type='int8')
            os.makedirs(os.path.dirname(cp), exist_ok=True)
            wav = cp[:-5] + '.wav'
            run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{a:.3f}', '-i', media, '-t', f'{b - a:.3f}', '-vn', '-ac', '1',
                 '-ar', '16000', wav])
            segs, _ = _WHISPER['m'].transcribe(wav, language=(lang or None), word_timestamps=True,
                                               condition_on_previous_text=False)
            words = [{'s': round(a + w.start, 2), 'e': round(a + w.end, 2), 'w': w.word.strip()}
                     for s in segs for w in (s.words or []) if w.word.strip()]
            os.remove(wav)
        except ImportError:
            words = None
        except Exception as e:
            print(f'   ⚠️  whisper fail ({e}) — YouTube words use kar raha hun')
            words = None
    if words is None:                                   # YouTube caption words ("[ __ ]" = censored swear)
        t = load_transcript(sid) or {}
        raw = [w for seg in t.get('segments', []) for w in seg['words'] if a < w['e'] and w['s'] < b]
        words, i = [], 0
        while i < len(raw):
            w = raw[i]
            if w['w'] == '[' and i + 2 < len(raw) and raw[i + 1]['w'].strip('_') == '' and raw[i + 2]['w'] == ']':
                words.append(dict(w, w='[__]'))
                i += 3
                continue
            words.append(dict(w))
            i += 1
    os.makedirs(os.path.dirname(cp), exist_ok=True)
    save_json(cp, words)
    return words


def clean_words(words):
    """[laughter] / [music] / >> hatao; '[ __ ]' -> '#$%!' (censored swear); gaaliyan -> 'swear' = starred."""
    out, inbr = [], False
    for w in words:
        tok = w['w']
        if re.fullmatch(r'\[\s*_*\s*\]', tok):
            out.append(dict(w, w='#$%!', swear='#$%!'))
            continue
        if tok.startswith('['):
            inbr = True
        skip = inbr or tok.startswith('>>')
        if tok.endswith(']'):
            inbr = False
        if not skip and re.search(r'\w', tok):
            st = slang.star(tok)
            out.append(dict(w, swear=st) if st else dict(w))
    return out


# ---------------------------------------------------------------- ASS
def ass_time(t):
    t = max(0, t)
    return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'


def ass_header(W, H):
    vert = H > W
    R = W * 1.45 if vert else H            # vertical: bade captions (phone)

    def st(name, size, prim, outc, back, border, outline, shadow, align, mv, ml=60, mr=60):
        return (f'Style: {name},Anton,{int(size)},{prim},&H00FFFFFF,{outc},{back},0,0,0,0,100,100,1,0,{border},'
                f'{int(outline)},{int(shadow)},{align},{int(ml)},{int(mr)},{int(mv)},1')
    k = R / 1080
    return '\n'.join([
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 0', '',
        '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, '
        'Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, '
        'MarginR, MarginV, Encoding',
        st('BIG', 150 * k, '&H00FFFFFF', '&H00000000', '&H64000000', 1, 10 * k, 4 * k, 2, H * 0.14),
        st('ANTON', 100 * k, '&H00FFFFFF', '&H00000000', '&H64000000', 1, 7 * k, 3 * k, 2, H * (0.17 if vert else 0.09)),
        st('KARA', 90 * k, '&H00FFFFFF', '&H00000000', '&H80000000', 1, 7 * k, 4 * k, 2, H * (0.17 if vert else 0.10)),
        st('BOX', 78 * k, '&H00FFFFFF', '&H50000000', '&H50000000', 3, 12 * k, 0, 2, H * 0.09),
        st('CLEAN', 64 * k, '&H00FFFFFF', '&H00000000', '&H90000000', 1, 4 * k, 3 * k, 2, H * 0.07),
        st('POP', 230 * k, '&H002020E6', '&H00FFFFFF', '&H96000000', 1, 14 * k, 6 * k, 5, 0),
        st('LABEL', 72 * k, '&H00000000', '&H0000D4FF', '&H0000D4FF', 3, 14 * k, 0, 7, H * 0.06, W * 0.04),
        st('LT', 60 * k, '&H00FFFFFF', '&H002020E6', '&H002020E6', 3, 14 * k, 0, 7, H * 0.05, W * 0.04),
        '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'])


def tok_text(w, upper=True):
    if w.get('swear'):
        return '{\\c' + RED + '}' + w['swear'] + '{\\c' + WHT + '}'
    t = re.sub(r'[{}\\]', '', w['w'])
    return t.upper() if upper else t


def chunks_of(ws, per):
    out, cur = [], []
    for w in ws:
        cur.append(w)
        if len(cur) >= per or re.search(r'[.?!,]$', w['w']):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def caption_events(ws, a, b, style, big, vert=False):
    ev = []
    if style == 'karaoke' and not big:
        chs = chunks_of(ws, 3 if vert else 4)
        for ci, ch in enumerate(chs):
            nxt = chs[ci + 1][0]['s'] if ci + 1 < len(chs) else 1e9
            for i, w in enumerate(ch):
                s = w['s'] - a
                e = (ch[i + 1]['s'] if i + 1 < len(ch) else min(ch[-1]['e'] + 0.25, nxt)) - a
                if e - s < 0.05:
                    continue
                parts = []
                for j, x in enumerate(ch):
                    t = x.get('swear') or re.sub(r'[{}\\]', '', x['w']).upper()
                    col = RED if x.get('swear') else (YEL if j == i else WHT)
                    parts.append('{\\c' + col + '}' + t)
                ev.append((s, min(e, b - a), 'KARA', ' '.join(parts)))
        return ev
    per = 2 if big else {'anton': 3, 'box': 4, 'clean': 6, 'karaoke': 3}[style]
    sty = 'BIG' if big else {'anton': 'ANTON', 'box': 'BOX', 'clean': 'CLEAN'}[style]
    chs = chunks_of(ws, per)
    for k, ch in enumerate(chs):
        s = ch[0]['s'] - a
        e = (chs[k + 1][0]['s'] if k + 1 < len(chs) else ch[-1]['e'] + 0.3) - a
        if e - s < 0.15:
            continue
        upper = style != 'clean' or big
        toks = [tok_text(w, upper) for w in ch]
        if (style == 'anton' or big) and not any(w.get('swear') for w in ch):
            ei = next((i for i, w in enumerate(ch) if EMPH.fullmatch(re.sub(r'[^\w$,.]', '', w['w']))), -1)
            if ei < 0 and big:
                ei = max(range(len(ch)), key=lambda i: len(ch[i]['w']))
            if ei >= 0:
                toks[ei] = '{\\c' + RED + '}' + toks[ei] + '{\\c' + WHT + '}'
        ev.append((s, min(e, b - a), sty, '{\\fad(40,0)}' + ' '.join(toks)))
    return ev


def pop_events(ws, a, b, W, H, rnd):
    """Gaali boli jaye -> beech mein bada laal starred lafz (F*CK OFF!) pop + halka ghooma hua."""
    ev = []
    for i, w in enumerate(ws):
        if not w.get('swear'):
            continue
        txt = w['swear']
        if i + 1 < len(ws) and re.sub(r'\W', '', ws[i + 1]['w']).lower() in POP_TAIL:
            txt += ' ' + re.sub(r'[^\w]', '', ws[i + 1]['w']).upper()
        s = w['s'] - a
        e = min(b - a, max(w['e'] - a + 0.35, s + 0.75))
        rot = rnd.choice([-8, -6, -4, 4, 6, 8])
        x, y = W // 2 + rnd.randint(-W // 12, W // 12), int(H * rnd.uniform(0.36, 0.46))
        ev.append((s, e, 'POP', f'{{\\pos({x},{y})\\frz{rot}\\fscx60\\fscy60\\t(0,110,\\fscx122\\fscy122)'
                                f'\\t(110,220,\\fscx100\\fscy100)\\fad(0,120)}}{txt}!'))
    return ev


def write_ass(path, W, H, events):
    lines = [ass_header(W, H)]
    for s, e, sty, txt in events:
        layer = 2 if sty == 'POP' else 1 if sty in ('LABEL', 'LT') else 0
        lines.append(f'Dialogue: {layer},{ass_time(s)},{ass_time(e)},{sty},,0,0,0,,{txt}')
    open(path, 'w', encoding='utf8').write('\n'.join(lines) + '\n')


# ---------------------------------------------------------------- render
def vchain(W, H, vertical):
    if vertical:
        fh = int(H * 0.62) // 2 * 2
        return (f'split[va][vb];[va]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,'
                f'eq=brightness=-0.08[bg];[vb]scale=-2:{fh},crop={W}:{fh}[fg];[bg][fg]overlay=0:{int(H * 0.16)},'
                f'setsar=1,fps={FPS}')
    return (f'scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,'
            f'fps={FPS}')


def render_clip(src, a, b, out, W, H, vertical, ass=None, flash=False, bleeps=()):
    d = b - a
    v = '[0:v]' + vchain(W, H, vertical)
    if flash:
        v += ',fade=t=in:st=0:d=0.16:color=white'
    if ass:
        fd = FONTS.replace('\\', '/').replace(':', '\\:')
        v += f",ass='{ass.replace(chr(92), '/').replace(':', chr(92) + ':')}':fontsdir='{fd}'"
    v += '[v]'
    fade = f'afade=t=in:st=0:d=0.04,afade=t=out:st={max(0, d - 0.10):.2f}:d=0.10'
    if bleeps:
        en = '+'.join(f'between(t,{max(0, s):.2f},{min(d, e):.2f})' for s, e in bleeps)
        aud = (f"[0:a]aresample=48000,aformat=channel_layouts=stereo,volume=0:enable='{en}'[m];"
               f"sine=frequency=1000:sample_rate=48000:duration={d:.3f},aformat=channel_layouts=stereo,volume=0.22,"
               f"volume=0:enable='not({en})'[bp];[m][bp]amix=inputs=2:normalize=0:duration=first,{fade}[a]")
    else:
        aud = f'[0:a]aresample=48000,{fade}[a]'
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{a:.3f}', '-t', f'{d:.3f}', '-i', src, '-filter_complex', v + ';' + aud,
         '-map', '[v]', '-map', '[a]', '-t', f'{d:.3f}', *ENC, out])


def card(src, t, text, out, W, H, vertical, secs=1.6, sub='', big_number=''):
    """Blurred frame + text (Pillow) -> chhota clip with silent audio. big_number = countdown '#3'."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    png = out + '.png'
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', '-filter_complex',
         '[0:v]' + vchain(W, H, vertical), png])
    im = Image.open(png).convert('RGB').filter(ImageFilter.GaussianBlur(18))
    im = Image.blend(im, Image.new('RGB', im.size, (0, 0, 0)), 0.55)
    dr = ImageDraw.Draw(im)
    fp = font_path()
    F = (lambda s: ImageFont.truetype(fp, s)) if fp else (lambda s: ImageFont.load_default())
    R = W if vertical else H
    words, size = text.upper().split(), int(R * (0.085 if big_number else 0.11))
    while True:
        f = F(size)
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
    top = (H - lh * len(lines)) // 2 + (int(R * 0.12) if big_number else 0)
    if big_number:
        bf = F(int(R * 0.30))
        bw = dr.textlength(big_number, font=bf)
        dr.text(((W - bw) // 2, top - int(R * 0.36)), big_number, font=bf, fill=(255, 212, 0),
                stroke_width=max(4, R // 90), stroke_fill=(0, 0, 0))
    for i, ln in enumerate(lines):
        x = (W - dr.textlength(ln, font=f)) // 2
        col = (230, 32, 32) if i == len(lines) - 1 and len(lines) > 1 else (255, 255, 255)
        dr.text((x, top + i * lh), ln, font=f, fill=col, stroke_width=max(2, size // 18), stroke_fill=(0, 0, 0))
    if sub and not big_number:
        fs = F(int(size * 0.55))
        dr.text(((W - dr.textlength(sub, font=fs)) // 2, top - int(size * 0.75)), sub, font=fs, fill=(255, 210, 0),
                stroke_width=max(2, size // 22), stroke_fill=(0, 0, 0))
    im.save(png)
    run(['ffmpeg', '-y', '-v', 'error', '-loop', '1', '-i', png, '-f', 'lavfi', '-i',
         'anullsrc=channel_layout=stereo:sample_rate=48000', '-t', f'{secs}', '-vf',
         f"fps={FPS},fade=t=in:st=0:d=0.15,fade=t=out:st={secs - 0.15}:d=0.15,format=yuv420p", *ENC, '-shortest', out])
    os.remove(png)


def pieces_of(x):
    """moment minus its "skip" ranges -> [(s, e)]"""
    out, cur = [], parse_t(x['start'])
    for sa, sb in sorted((parse_t(p), parse_t(q)) for p, q in x.get('skip', [])):
        if sa > cur:
            out.append((cur, sa))
        cur = max(cur, sb)
    if parse_t(x['end']) > cur:
        out.append((cur, parse_t(x['end'])))
    return [(s, e) for s, e in out if e - s >= 0.5]


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--template', default='P01')
    ap.add_argument('--captions', choices=['hook', 'all', 'off'])
    ap.add_argument('--cap-style', choices=['anton', 'karaoke', 'box', 'clean'])
    ap.add_argument('--no-opening', action='store_true')
    ap.add_argument('--format', choices=['16:9', '9:16'])
    ap.add_argument('--height', type=int, default=1080)
    ap.add_argument('--preview', action='store_true')
    ap.add_argument('--full-episodes', action='store_true')
    ap.add_argument('--limit', type=int, default=0, help='sirf pehle N moments (demo / test)')
    ap.add_argument('--no-whisper', action='store_true')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--out')
    ap.add_argument('--cards', action='store_true', help='(purana flag) = chapter cards')
    a = ap.parse_args()
    need('ffmpeg')
    T = templates.get(a.template)
    if a.captions:
        T['captions'] = a.captions
    if a.cap_style:
        T['cap_style'] = a.cap_style
    if a.no_opening:
        T['opening'] = 'none'
    if a.format:
        T['format'] = a.format
    if a.cards and T['cards'] == 'off':
        T['cards'] = 'chapter'
    pdir = project_dir(a.project)
    sources = json.load(open(os.path.join(pdir, 'sources.json')))
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in sources}
    langs = {s['id']: ((load_transcript(s['id']) or {}).get('lang') or '').split('-')[0] or None for s in sources}
    vertical = T['format'] == '9:16'
    if vertical:
        H = 854 if a.preview else 1920
        W = H * 9 // 16
    else:
        H = 480 if a.preview else a.height
        W = H * 16 // 9
    W -= W % 2
    rnd = random.Random(a.project + T['id'])

    if a.full_episodes:
        m = {'title': a.project, 'hook': [],
             'moments': [{'src': k, 'start': 0, 'end': duration(v), 'title': k} for k, v in srcs.items()]}
        T.update(opening='none', captions='off', slang_pop=False, bleep=False)
    else:
        mp = os.path.join(pdir, 'moments.json')
        if not os.path.exists(mp):
            sys.exit('❌ moments.json nahi. Pehle: moments.py scan + (Claude picks) ya moments.py auto')
        m = json.load(open(mp, encoding='utf8'))
    moments = m.get('moments', [])[:a.limit] if a.limit else m.get('moments', [])
    opening = (m.get('highlights') or m.get('hook') or []) if T['opening'] != 'none' else []
    hl = T['opening'] == 'highlights'

    tmp = tempfile.mkdtemp(prefix='pm_', dir=os.path.join(pdir, 'out'))
    jobs, order = [], []

    def add(kind, **kw):
        p = os.path.join(tmp, f'{len(order):03d}.mp4')
        order.append(p)
        jobs.append((kind, p, kw))

    for x in opening:
        add('clip', src=x['src'], s=parse_t(x['start']), e=parse_t(x['end']), caps=T['captions'] != 'off', big=True,
            label='IN THIS VIDEO' if hl else '', flash=hl, pop=T['slang_pop'] and hl, bleep=T['bleep'], lt='')
    if m.get('title') and (hl or T['cards'] in ('chapter', 'countdown')) and moments:
        add('card', src=moments[0]['src'], at=parse_t(moments[0]['start']) + 3, text=m['title'], secs=1.8, sub='', num='')
    marks, N = [], len(moments)
    for k, x in enumerate(moments):
        marks.append((len(order), x.get('title') or f'Moment {k + 1}'))
        if T['cards'] == 'chapter' and x.get('title'):
            add('card', src=x['src'], at=parse_t(x['start']) + 1, text=x['title'], secs=1.4, sub=f'#{k + 1}', num='')
        elif T['cards'] == 'countdown':
            add('card', src=x['src'], at=parse_t(x['start']) + 1, text=x.get('title', ''), secs=1.6, sub='',
                num=f'#{N - k}')
        for pi, (s_, e_) in enumerate(pieces_of(x)):
            lt = f"#{k + 1}  {x['title'].upper()}" if T['cards'] == 'lowerthird' and x.get('title') else ''
            add('clip', src=x['src'], s=s_, e=e_, caps=T['captions'] == 'all', big=False, label='',
                flash=T['flash'] and pi == 0, pop=T['slang_pop'], bleep=T['bleep'], lt=lt)

    # words pass (sequential — Whisper is not thread-safe) only where needed
    need_words = [j for j in jobs if j[0] == 'clip' and (j[2]['caps'] or j[2]['pop'] or j[2]['bleep'])]
    if need_words:
        print(f'📝 words for {len(need_words)} clips (gaaliyan ke liye Whisper) ...', flush=True)
    for i, (_, p, kw) in enumerate(need_words, 1):
        ws = clip_words(pdir, kw['src'], srcs[kw['src']], kw['s'], kw['e'], langs.get(kw['src']), not a.no_whisper)
        kw['words'] = clean_words(ws)
        print(f'   {i}/{len(need_words)}', end='\r', flush=True)

    def do(job):
        kind, p, kw = job
        if kind == 'card':
            card(srcs[kw['src']], kw['at'], kw['text'], p, W, H, vertical, kw['secs'], kw['sub'], kw['num'])
            return p
        s, e, ws = kw['s'], kw['e'], kw.get('words', [])
        ev = []
        if kw['caps'] and ws:
            ev += caption_events(ws, s, e, T['cap_style'], kw['big'], vertical)
        if kw['pop'] and ws:
            ev += pop_events(ws, s, e, W, H, rnd)
        if kw['label']:
            ev.append((0, e - s, 'LABEL', kw['label']))
        if kw['lt']:
            ev.append((0.2, e - s, 'LT', '{\\fad(150,150)}' + kw['lt']))
        bleeps = [(w['s'] - s - 0.06, max(w['e'] - s + 0.06, w['s'] - s + 0.35)) for w in ws if w.get('swear')] if kw['bleep'] else []
        ass = None
        if ev:
            ass = p + '.ass'
            write_ass(ass, W, H, ev)
        render_clip(srcs[kw['src']], s, e, p, W, H, vertical, ass, kw['flash'], bleeps)
        return p

    print(f"🎬 {T['id']} {T['name']}: rendering {len(jobs)} parts at {W}x{H} ...", flush=True)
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
    name = a.out or (a.project + ('' if T['id'] == 'P01' else '_' + T['id']) + ('_preview' if a.preview else ''))
    final = os.path.join(pdir, 'out', name + '.mp4')
    print('🔊 loudness -14 LUFS ...', flush=True)
    run(['ffmpeg', '-y', '-v', 'error', '-i', joined, '-c:v', 'copy', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', final])
    starts, acc = [], 0.0
    for p in order:
        starts.append(acc)
        acc += duration(p)
    lines = ['0:00 Intro'] + [f'{ts_short(starts[i])} {title}' for i, title in marks]
    open(os.path.join(pdir, 'out', 'chapters.txt'), 'w', encoding='utf8').write('\n'.join(lines) + '\n')
    shutil.rmtree(tmp, ignore_errors=True)
    total = duration(final)
    print(f'✅ {os.path.relpath(final)}  ({ts_short(total)})  + out/chapters.txt')
    if not a.preview and not a.limit:
        count_video(total, 'long' if a.full_episodes else T['id'])


if __name__ == '__main__':
    main()
