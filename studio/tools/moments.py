#!/usr/bin/env python3
"""Best moments dhoondo — transcript + audio (loudness, hansi, reaction words). Koi API key nahi.

  python3 studio/tools/moments.py scan <project> [--min 30 --max 150 --top 40]
      -> <project>/candidates.md  (Claude ye parh kar moments.json likhta hai)  + candidates.json
  python3 studio/tools/moments.py auto <project> [--n 12 | --target 60] [--order time|score|countdown --hook 5]
      -> moments.json khud (top N, overlap ke baghair) — jaldi ke liye / Claude ke picks ki base
  python3 studio/tools/moments.py check <project>
      -> moments.json validate + start/end ko jumlon ki boundary par snap; total length batata hai

moments.json:
{
  "title": "The WORST Guests Ever",
  "hook":    [{"src": "<id>", "start": "12:03.2", "end": "12:07.9"}],          # cold open (3-6 bites, 2-6 s each)
  "moments": [{"src": "<id>", "start": "12:00", "end": "14:10", "title": "He has $80K car debt"}]
}
"""
import argparse, json, math, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, load_transcript, save_json, ts_short, hms, parse_t, need  # noqa: E402

# reaction / drama words (lowercase, multi-language). Weighted lightly — transcript text matters most to Claude.
LEX = {
    'strong': r"\b(what\?*!|are you serious|oh my god|omg|no way|wtf|holy shit|what the (fuck|hell)|shut up|get out|"
              r"you'?re (insane|crazy|delusional)|that'?s insane|i'?m done|unbelievable|ridiculous|"
              r"no mames|qu[eé] pedo|est[aá]s loco|c[aá]llate|dios m[ií]o|caralho|meu deus|n[aã]o acredito|"
              r"alter|krass|wahnsinn|madonna|ma sei pazzo|incredibile)\b",
    'swear': r"\b(fuck\w*|shit\w*|bitch\w*|damn|asshole|bullshit|pinche|cabr[oó]n|mierda|puta\w*|porra|merda|"
             r"schei(ss|ß)e|cazzo|vaffanculo|stronz\w*)\b",
    'money': r"(\$\s?\d[\d,.]*\s?(k|thousand|million)?|\b\d+\s?(k|thousand|grand|million)\b|\bdebt\b|\bcredit card\b|"
             r"\bsalary\b|\brent\b|\bloan\b|\bdeuda\b|\bd[ií]vida\b)",
    'laugh': r"(\[(laughter|laughs|applause|risas|risos|lachen|risate)\]|\(laughs?\)|\bhaha\w*|\bjaja\w*|\bkkkk+|\brsrs+|"
             r"ㅋㅋ+|\bw{3,}\b|笑)",
}
LEXC = {k: re.compile(v, re.I) for k, v in LEX.items()}
W = {'strong': 1.6, 'swear': 0.8, 'money': 0.5, 'laugh': 2.2}


def audio_rms(path, step=0.5, sr=8000):
    """mono RMS (dB) har `step` sec par, ffmpeg se numpy mein."""
    import numpy as np
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'],
                       capture_output=True)
    a = np.frombuffer(p.stdout, dtype=np.int16).astype(np.float32)
    n = int(sr * step)
    if len(a) < n:
        return np.zeros(1), step
    a = a[:len(a) // n * n].reshape(-1, n)
    rms = np.sqrt((a ** 2).mean(axis=1) + 1e-9)
    return 20 * np.log10(rms / 32768 + 1e-9), step


def seg_features(segs, db, step):
    import numpy as np
    ok = db[db > -60]
    mu, sd = (float(ok.mean()), float(ok.std()) or 1.0) if len(ok) else (-30.0, 6.0)
    feats = []
    for s in segs:
        i0, i1 = int(s['s'] / step), max(int(s['s'] / step) + 1, int(math.ceil(s['e'] / step)))
        chunk = db[i0:i1] if i0 < len(db) else np.array([mu])
        loud = (float(np.percentile(chunk, 90)) - mu) / sd if len(chunk) else 0.0
        txt = s['text']
        hits = {k: len(c.findall(txt)) for k, c in LEXC.items()}
        dur = max(0.5, s['e'] - s['s'])
        wps = len(s.get('words', txt.split())) / dur
        punct = txt.count('!') + 0.5 * txt.count('?')
        score = max(0.0, loud) * 1.0 + sum(W[k] * min(v, 3) for k, v in hits.items()) + 0.3 * punct + \
            (0.6 if wps > 3.6 else 0)
        feats.append(dict(loud=round(loud, 2), hits={k: v for k, v in hits.items() if v}, wps=round(wps, 1),
                          score=round(score, 2)))
    return feats


def windows(segs, feats, vid, lo, hi):
    """Har jumle se shuru ho kar lo..hi sec tak ki windows; score = shiddat (per-sec) + peaks."""
    out = []
    n = len(segs)
    for i in range(n):
        tot, peak, j = 0.0, 0.0, i
        while j < n and segs[j]['e'] - segs[i]['s'] <= hi:
            tot += feats[j]['score']
            peak = max(peak, feats[j]['score'])
            d = segs[j]['e'] - segs[i]['s']
            if d >= lo:
                dens = tot / d * 30          # points per 30 s
                out.append(dict(src=vid, i=i, j=j, start=segs[i]['s'], end=segs[j]['e'], dur=round(d, 1),
                                score=round(dens + 0.6 * peak + 0.15 * math.log1p(d), 2)))
            j += 1
    return out


def sponsor_segments(vid):
    """SponsorBlock (free, no key): ads / self-promo / intro / outro ke hisse — inhe moments mein mat lo."""
    import urllib.request
    url = ('https://sponsor.ajay.app/api/skipSegments?videoID=' + vid +
           '&categories=%5B%22sponsor%22,%22selfpromo%22,%22interaction%22,%22intro%22,%22outro%22%5D')
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'pm-studio/1'}),
                                             timeout=15))
        return [tuple(x['segment']) for x in r]
    except Exception:
        return []


def pick(cands, k, gap=4.0):
    chosen = []
    for c in sorted(cands, key=lambda c: -c['score']):
        if all(c['src'] != o['src'] or c['end'] + gap < o['start'] or c['start'] > o['end'] + gap for o in chosen):
            chosen.append(c)
            if len(chosen) >= k:
                break
    return chosen


def load_sources(pdir):
    sp = os.path.join(pdir, 'sources.json')
    if not os.path.exists(sp):
        sys.exit('❌ sources.json nahi. Pehle: python3 studio/tools/fetch.py <project> <url>')
    return json.load(open(sp, encoding='utf8'))


def scan(pdir, lo, hi, top):
    need('ffmpeg')
    allc, report = [], []
    for s in load_sources(pdir):
        t = load_transcript(s['id'])
        if not t:
            print(f"⚠️  {s['id']}: transcript nahi — skip")
            continue
        segs = t['segments']
        print(f"🔎 {s['id']}: {len(segs)} lines, audio check ...", flush=True)
        db, step = audio_rms(os.path.join(pdir, s['file']))
        feats = seg_features(segs, db, step)
        ads = sponsor_segments(s['id'])
        if ads:
            print(f"   SponsorBlock: {len(ads)} ad/promo hisse skip")
        cands = [c for c in windows(segs, feats, s['id'], lo, hi)
                 if not any(c['start'] < b and c['end'] > a for a, b in ads)]
        best = pick(cands, top)
        for c in best:
            c['text'] = ' '.join(x['text'] for x in segs[c['i']:c['j'] + 1])
            hits = {}
            for f in feats[c['i']:c['j'] + 1]:
                for k, v in f['hits'].items():
                    hits[k] = hits.get(k, 0) + v
            c['why'] = ', '.join(f'{k}×{v}' for k, v in sorted(hits.items(), key=lambda x: -x[1])) or 'loud/fast talk'
        # short punchy bites for the cold open
        # short punchy bites for the opening / highlights — gaali wali lines ("[ __ ]" / swear words) upar
        def _sw(t):
            return t.count('[ __ ]') + len(LEXC['swear'].findall(t))
        bites = sorted(({'src': s['id'], 'start': g['s'], 'end': g['e'], 'text': g['text'],
                         'score': round(f['score'] + 3.0 * min(_sw(g['text']), 2), 2), 'swear': _sw(g['text'])}
                        for g, f in zip(segs, feats) if 1.5 <= g['e'] - g['s'] <= 7), key=lambda b: -b['score'])[:15]
        allc += best
        report.append((s, best, bites, t))
    allc.sort(key=lambda c: -c['score'])
    save_json(os.path.join(pdir, 'candidates.json'), [{k: v for k, v in c.items() if k not in ('i', 'j')} for c in allc])
    md = [f'# Candidates — {os.path.basename(pdir)}\n',
          'Claude: neeche har window parho. Sirf woh lo jo bina context ke samajh aaye aur jismein payoff ho '
          '(roast, gussa, shock reveal, hansi, walk-out, ajeeb jawab). Start/end ko jumle ki shuruaat/akhir par rakho, '
          'set-up chahiye to pehle 5-15 s add karo. Phir moments.json likho (format: moments.py ke upar).\n']
    for s, best, bites, t in report:
        md.append(f"\n## Source `{s['id']}` — {t.get('title', '')}  ({t.get('channel', '')}, {ts_short(t.get('duration') or 0)})\n")
        for r, c in enumerate(sorted(best, key=lambda c: -c['score']), 1):
            txt = c['text'] if len(c['text']) < 900 else c['text'][:900] + ' …'
            md.append(f"**#{r}  {ts_short(c['start'])} → {ts_short(c['end'])}  ({c['dur']:.0f}s)  score {c['score']}**  "
                      f"_{c['why']}_  \n`\"src\": \"{s['id']}\", \"start\": \"{hms(c['start'])}\", \"end\": \"{hms(c['end'])}\"`\n\n> {txt}\n")
        md.append('\n**Highlights / cold-open bites (2-7 s) — 🔞 = gaali wali line (highlights mein zaroor 2-3 lo):**\n')
        for b in bites:
            md.append(f"- {'🔞 ' if b['swear'] else ''}`{hms(b['start'])} → {hms(b['end'])}` ({b['score']}) {b['text'][:140]}")
    open(os.path.join(pdir, 'candidates.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
    print(f"✅ {len(allc)} candidates -> {os.path.relpath(os.path.join(pdir, 'candidates.md'))}")


def auto(pdir, n, order, nhook, title, target=0):
    cj = os.path.join(pdir, 'candidates.json')
    if not os.path.exists(cj):
        sys.exit('❌ pehle: moments.py scan <project>')
    cands = json.load(open(cj, encoding='utf8'))
    if target:                                   # 1 ghanta+ : itne moments jab tak total >= target minutes
        best, tot = [], 0.0
        for c in pick(cands, 10 ** 6):
            best.append(c)
            tot += c['dur']
            if tot >= target * 60:
                break
        if tot < target * 60:
            print(f'⚠️  sirf {tot / 60:.0f} min mile — aur episodes do (fetch.py) ya scan --max 240 --top 40')
    else:
        best = pick(cands, n)
    if order == 'time':
        best.sort(key=lambda c: (c['src'], c['start']))
    elif order == 'countdown':
        best.sort(key=lambda c: c['score'])          # sab se acha aakhir mein
    hook = []
    for c in sorted(best, key=lambda c: -c['score'])[:nhook]:
        t = load_transcript(c['src'])
        segs = [s for s in t['segments'] if c['start'] <= s['s'] and s['e'] <= c['end'] and 1.5 <= s['e'] - s['s'] <= 7]
        if segs:
            from_feats = max(segs, key=lambda s: len(s['text']) * (2 if re.search(r'[!?]', s['text']) else 1) *
                             (4 if ('[ __ ]' in s['text'] or LEXC['swear'].search(s['text'])) else 1))
            hook.append({'src': c['src'], 'start': hms(from_feats['s']), 'end': hms(from_feats['e'])})
    m = {'title': title or os.path.basename(pdir), 'hook': hook,
         'moments': [{'src': c['src'], 'start': hms(c['start']), 'end': hms(c['end']),
                      'title': re.sub(r'>>|\[[^\]]*\]', '', c.get('text', '')).split('.')[0].strip()[:50].rsplit(' ', 1)[0]} for c in best]}
    save_json(os.path.join(pdir, 'moments.json'), m)
    print(f"✅ moments.json: {len(best)} moments, hook {len(hook)} bites, ~{sum(c['dur'] for c in best) / 60:.1f} min")


def snap(t, segs, edge):
    """start -> us jumle ki shuruaat jismein t hai; end -> jumle ka akhir."""
    if edge == 'start':
        cand = [s['s'] for s in segs if s['s'] <= t + 0.4]
        return max(cand) if cand else t
    cand = [s['e'] for s in segs if s['e'] >= t - 0.4]
    return min(cand) if cand else t


def check(pdir, do_snap=True):
    mp = os.path.join(pdir, 'moments.json')
    if not os.path.exists(mp):
        sys.exit('❌ moments.json nahi')
    m = json.load(open(mp, encoding='utf8'))
    srcs = {s['id']: s for s in load_sources(pdir)}
    total, problems = 0.0, []
    for kind in ('hook', 'moments'):
        for k, x in enumerate(m.get(kind, [])):
            if x['src'] not in srcs:
                problems.append(f"{kind}[{k}] src {x['src']} sources.json mein nahi")
                continue
            a, b = parse_t(x['start']), parse_t(x['end'])
            t = load_transcript(x['src'])
            if do_snap and t and kind == 'moments':
                a, b = snap(a, t['segments'], 'start'), snap(b, t['segments'], 'end')
                x['start'], x['end'] = hms(a), hms(b)
            if b - a < 1:
                problems.append(f'{kind}[{k}] bohat chhota ({b - a:.1f}s)')
            total += b - a
    if problems:
        print('❌ ' + '\n❌ '.join(problems))
        sys.exit(1)
    save_json(mp, m)
    print(f"✅ moments.json ok — {len(m.get('moments', []))} moments + {len(m.get('hook', []))} hook bites, "
          f"total ≈ {total / 60:.1f} min")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['scan', 'auto', 'check'])
    ap.add_argument('project')
    ap.add_argument('--min', type=float, default=30)
    ap.add_argument('--max', type=float, default=150)
    ap.add_argument('--top', type=int, default=30)
    ap.add_argument('--n', type=int, default=12)
    ap.add_argument('--order', choices=['time', 'score', 'countdown'], default='score')
    ap.add_argument('--hook', type=int, default=5)
    ap.add_argument('--title')
    ap.add_argument('--target', type=float, default=0, help='auto: kul itne minute (1 ghanta+ = 60)')
    ap.add_argument('--no-snap', action='store_true')
    a = ap.parse_args()
    pdir = project_dir(a.project)
    if a.cmd == 'scan':
        scan(pdir, a.min, a.max, a.top)
    elif a.cmd == 'auto':
        auto(pdir, a.n, a.order, a.hook, a.title, a.target)
    else:
        check(pdir, not a.no_snap)


if __name__ == '__main__':
    main()
