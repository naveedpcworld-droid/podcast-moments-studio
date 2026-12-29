#!/usr/bin/env python3
"""Transcripts — EGO Lite browser se (YouTube ka "Show transcript" panel; owner rule), warna yt-dlp captions. Free, koi key nahi.

  python3 studio/tools/transcripts.py get <url|id> [--lang es]       # ek video
  python3 studio/tools/transcripts.py channel @CalebHammer --limit 20 [--min-minutes 20]
  python3 studio/tools/transcripts.py all --lang English --limit 5      # list ke saare channels (lambi chalti hai)
  python3 studio/tools/transcripts.py whisper <id> <video/audio file>   # captions na hon to local Whisper (free)
  python3 studio/tools/transcripts.py show <id> [--from 10:00 --to 15:00]

Save: studio/data/transcripts/<id>.json (segments + words) aur <id>.txt (har line pe [m:ss] text).
Order: video ki apni original-language captions (manual > auto). Captions na mile to `whisper` chalao.
"""
import argparse, csv, html, json, os, re, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import TRANSCRIPTS, VIDEOS, DATA, run, ytdlp, vid_id, save_json, ts_short, parse_t  # noqa: E402

UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36'}
LANG_CODES = {'english': 'en', 'spanish': 'es', 'portuguese': 'pt', 'german': 'de', 'italian': 'it', 'korean': 'ko',
              'japanese': 'ja', 'french': 'fr', 'indonesian': 'id', 'turkish': 'tr', 'dutch': 'nl', 'polish': 'pl',
              'russian': 'ru', 'urdu': 'ur', 'punjabi': 'pa', 'malay': 'ms', 'ukrainian': 'uk', 'chinese': 'zh'}


def info(vid):
    r = run(ytdlp() + ['-J', '--skip-download', '--no-warnings', f'https://www.youtube.com/watch?v={vid}'], check=False)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or '').strip().splitlines()[-1:] or 'yt-dlp failed')
    return json.loads(r.stdout)


def pick_track(inf, lang=None):
    """Original-language track: manual subs > '<lang>-orig' auto > auto in video language > en."""
    subs, auto = inf.get('subtitles') or {}, inf.get('automatic_captions') or {}
    vlang = (lang or inf.get('language') or '').split('-')[0].lower()
    for k in subs:
        if k.split('-')[0].lower() == vlang and k != 'live_chat':
            return k, subs[k], 'manual'
    if vlang:
        for k in (f'{vlang}-orig', vlang):
            if k in auto:
                return k, auto[k], 'auto'
        for k in auto:
            if k.split('-')[0].lower() == vlang:
                return k, auto[k], 'auto'
    orig = [k for k in auto if k.endswith('-orig')]
    if len(orig) == 1:                       # language unknown: the single original track
        return orig[0], auto[orig[0]], 'auto'
    for d, src in ((subs, 'manual'), (auto, 'auto')):
        if 'en' in d:
            return 'en', d['en'], src
    return None, None, None


def fetch(url, tries=4):
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read().decode('utf8')
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(4 * (i + 1))


def parse_json3(j):
    """YouTube json3 -> words [{'s','e','w'}] (auto captions have per-word offsets)."""
    words = []
    for ev in j.get('events', []):
        segs = ev.get('segs')
        if not segs or 'tStartMs' not in ev:
            continue
        t0, dur = ev['tStartMs'] / 1000, ev.get('dDurationMs', 0) / 1000
        toks = [(t0 + s.get('tOffsetMs', 0) / 1000, html.unescape(s.get('utf8', ''))) for s in segs]
        toks = [(t, w) for t, w in toks if w.strip()]
        if not toks:
            continue
        has_offsets = any('tOffsetMs' in s for s in segs[1:])
        if not has_offsets and len(toks) == 1:          # manual caption line -> spread words evenly
            parts = toks[0][1].replace('\n', ' ').split()
            step = dur / max(1, len(parts))
            toks = [(t0 + i * step, p) for i, p in enumerate(parts)]
        for t, w in toks:
            for p in w.replace('\n', ' ').split():
                words.append({'s': round(t, 2), 'w': p})
    words.sort(key=lambda x: x['s'])
    for a, b in zip(words, words[1:]):
        a['e'] = round(min(b['s'], a['s'] + 1.5), 2)
    if words:
        words[-1]['e'] = round(words[-1]['s'] + 0.6, 2)
    return words


def segments_from_words(words, max_gap=0.9, max_len=14.0):
    """Words -> sentence-ish segments (split on . ? ! or pauses)."""
    segs, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        end_punct = re.search(r'[.?!。？！]["\')\]]*$', w['w'])
        gap = (nxt['s'] - w['e']) if nxt else 9
        if nxt is None or end_punct or gap > max_gap or (w['e'] - cur[0]['s']) > max_len:
            segs.append({'s': cur[0]['s'], 'e': cur[-1]['e'], 'text': ' '.join(x['w'] for x in cur), 'words': cur})
            cur = []
    return segs


def save(vid, words, meta):
    segs = segments_from_words(words)
    obj = dict(meta, id=vid, segments=segs, n_words=len(words))
    save_json(os.path.join(TRANSCRIPTS, f'{vid}.json'), obj)
    with open(os.path.join(TRANSCRIPTS, f'{vid}.txt'), 'w', encoding='utf8') as f:
        f.write(f"# {meta.get('title', '')}\n# {meta.get('channel', '')} | {meta.get('lang', '')} ({meta.get('source', '')})"
                f" | https://youtu.be/{vid}\n")
        for s in segs:
            f.write(f"[{ts_short(s['s'])}] {s['text']}\n")
    return obj


def get(vid, lang=None, force=False, quiet=False):
    vid = vid_id(vid)
    out = os.path.join(TRANSCRIPTS, f'{vid}.json')
    if os.path.exists(out) and not force:
        if not quiet:
            print(f'✓ already have {vid}')
        return json.load(open(out, encoding='utf8'))
    import ego                                   # owner rule: pehle EGO Lite browser
    if ego.available() and not os.environ.get('PM_NO_EGO'):
        try:
            words, meta = ego.transcript(vid, lang)
            if len(words) > 20:
                obj = save(vid, words, meta)
                if not quiet:
                    print(f"✅ {vid}  {len(obj['segments'])} lines, {len(words)} words  [{meta['lang']}/EGO Lite]  {(meta['title'] or '')[:70]}")
                return obj
        except Exception as e:
            if not quiet:
                print(f'   EGO Lite transcript nahi mila ({str(e)[:80]}) — yt-dlp try ...')
    inf = info(vid)
    key, fmts, src = pick_track(inf, lang)
    if not key:
        print(f'⚠️  {vid}: captions nahi mile. Video download karke chalao: transcripts.py whisper {vid} <file>')
        return None
    j3 = next((f for f in fmts if f.get('ext') == 'json3'), None)
    if not j3:
        print(f'⚠️  {vid}: json3 captions nahi')
        return None
    words = parse_json3(json.loads(fetch(j3['url'])))
    meta = dict(title=inf.get('title'), channel=inf.get('channel'), channel_id=inf.get('channel_id'),
                duration=inf.get('duration'), views=inf.get('view_count'), upload_date=inf.get('upload_date'),
                lang=key.replace('-orig', ''), source=src)
    obj = save(vid, words, meta)
    if not quiet:
        print(f"✅ {vid}  {len(obj['segments'])} lines, {len(words)} words  [{meta['lang']}/{src}]  {meta['title'][:70]}")
    return obj


def whisper(vid, media, lang=None, model='small'):
    """Local Whisper (faster-whisper ya openai-whisper). Free; slow on CPU."""
    vid = vid_id(vid)
    words = []
    try:
        from faster_whisper import WhisperModel
        m = WhisperModel(model, device='auto', compute_type='int8')
        segs, inf = m.transcribe(media, language=lang, word_timestamps=True, vad_filter=True)
        for s in segs:
            for w in s.words or []:
                words.append({'s': round(w.start, 2), 'e': round(w.end, 2), 'w': w.word.strip()})
        lang = inf.language
    except ImportError:
        try:
            import whisper as ow
        except ImportError:
            sys.exit('❌ Whisper nahi hai. `pip install faster-whisper` (ya CHECK-MY-PC.py --fix --whisper)')
        r = ow.load_model(model).transcribe(media, language=lang, word_timestamps=True)
        lang = r.get('language')
        for s in r['segments']:
            for w in s.get('words', []):
                words.append({'s': round(w['start'], 2), 'e': round(w['end'], 2), 'w': w['word'].strip()})
    obj = save(vid, [w for w in words if w['w']], dict(title=os.path.basename(media), lang=lang, source='whisper'))
    print(f"✅ whisper {vid}: {len(obj['segments'])} lines")
    return obj


def channel_videos(handle):
    p = os.path.join(VIDEOS, handle.lstrip('@').lower() + '.csv')
    if not os.path.exists(p):
        sys.exit(f'❌ pehle video list banao: python3 studio/tools/channels.py videos {handle}')
    return list(csv.DictReader(open(p, encoding='utf8')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['get', 'channel', 'all', 'whisper', 'show'])
    ap.add_argument('target', nargs='?')
    ap.add_argument('media', nargs='?')
    ap.add_argument('--lang')
    ap.add_argument('--limit', type=int, default=10)
    ap.add_argument('--min-minutes', type=float, default=20)
    ap.add_argument('--sort', choices=['views', 'newest'], default='views')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--from', dest='frm')
    ap.add_argument('--to')
    a = ap.parse_args()
    os.makedirs(TRANSCRIPTS, exist_ok=True)
    if a.cmd == 'get':
        get(a.target, a.lang, a.force)
    elif a.cmd == 'whisper':
        whisper(a.target, a.media, a.lang)
    elif a.cmd == 'show':
        t = json.load(open(os.path.join(TRANSCRIPTS, f'{vid_id(a.target)}.json'), encoding='utf8'))
        lo, hi = parse_t(a.frm or 0), parse_t(a.to or 1e9)
        for s in t['segments']:
            if lo <= s['s'] <= hi:
                print(f"[{ts_short(s['s'])}] {s['text']}")
    elif a.cmd in ('channel', 'all'):
        if a.cmd == 'channel':
            handles = [a.target]
        else:
            rows = list(csv.DictReader(open(os.path.join(DATA, 'channels.csv'), encoding='utf8')))
            handles = [r['handle'] for r in rows if not a.lang or r['language'].lower() == a.lang.lower()]
        for h in handles:
            try:
                vids = channel_videos(h)
            except SystemExit as e:
                print(e)
                continue
            vids = [v for v in vids if float(v.get('minutes') or 0) >= a.min_minutes]
            if a.sort == 'views':
                vids.sort(key=lambda v: -int(v.get('views') or 0))
            print(f'== {h}: {min(a.limit, len(vids))} videos')
            for v in vids[:a.limit]:
                try:
                    lg = LANG_CODES.get(a.lang.lower(), a.lang) if a.lang else None
                    get(v['id'], lg, a.force)
                except Exception as e:
                    print(f"⚠️  {v['id']}: {e}")
                time.sleep(1.5)


if __name__ == '__main__':
    main()
