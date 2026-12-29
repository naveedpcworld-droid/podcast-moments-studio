#!/usr/bin/env python3
"""Podcast channels list + har channel ki videos ki list (free, yt-dlp, koi key nahi).

  python3 studio/tools/channels.py list [--lang English] [--niche roast] [--min-views 300000]
  python3 studio/tools/channels.py videos @CalebHammer [--limit 300]     # -> studio/data/videos/calebhammer.csv
  python3 studio/tools/channels.py videos all [--lang Spanish]            # list ke saare channels
  python3 studio/tools/channels.py top @CalebHammer [--min-minutes 30] [--n 20]   # sab se zyada views wale episodes

channels.csv columns: name, handle, url, language, niche, subscribers, median_views, what
"""
import argparse, csv, os, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, VIDEOS, run, ytdlp  # noqa: E402

CSV = os.path.join(DATA, 'channels.csv')


def channels():
    return list(csv.DictReader(open(CSV, encoding='utf8')))


def fmt(n):
    n = int(float(n or 0))
    return f'{n / 1e6:.1f}M' if n >= 1e6 else f'{n / 1e3:.0f}K' if n >= 1e3 else str(n)


def fetch_videos(handle, limit=300):
    """/videos + /streams tabs -> list of dicts. Pehle EGO Lite browser (owner rule), warna yt-dlp."""
    import ego
    if ego.available() and not os.environ.get('PM_NO_EGO'):
        try:
            v = ego.videos(handle, limit)
            if v:
                return v
        except Exception as e:
            print(f'   EGO Lite list nahi mili ({str(e)[:80]}) — yt-dlp ...')
    base = f"https://www.youtube.com/{handle if handle.startswith('@') else '@' + handle}"
    out, seen = [], set()
    for tab in ('videos', 'streams'):
        r = run(ytdlp() + ['--flat-playlist', '--no-warnings', '--playlist-end', str(limit), '--print',
                           '%(id)s\t%(view_count)s\t%(duration)s\t%(title)s', f'{base}/{tab}'], check=False)
        for ln in r.stdout.splitlines():
            p = ln.split('\t')
            if len(p) < 4 or p[0] in seen:
                continue
            seen.add(p[0])
            dur = float(p[2]) if p[2] not in ('NA', 'None', '') else 0
            out.append(dict(id=p[0], views=p[1] if p[1] not in ('NA', 'None') else 0,
                            minutes=round(dur / 60, 1), title=p[3], tab=tab,
                            url=f'https://www.youtube.com/watch?v={p[0]}'))
    return out


def save_videos(handle, rows):
    os.makedirs(VIDEOS, exist_ok=True)
    p = os.path.join(VIDEOS, handle.lstrip('@').lower() + '.csv')
    with open(p, 'w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=['id', 'views', 'minutes', 'title', 'tab', 'url'])
        w.writeheader()
        w.writerows(rows)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'videos', 'top'])
    ap.add_argument('target', nargs='?')
    ap.add_argument('--lang')
    ap.add_argument('--niche')
    ap.add_argument('--min-views', type=int, default=0)
    ap.add_argument('--limit', type=int, default=300)
    ap.add_argument('--min-minutes', type=float, default=20)
    ap.add_argument('--n', type=int, default=20)
    a = ap.parse_args()
    rows = channels()
    if a.lang:
        rows = [r for r in rows if r['language'].lower().startswith(a.lang.lower())]
    if a.niche:
        rows = [r for r in rows if a.niche.lower() in r['niche'].lower()]
    rows = [r for r in rows if int(float(r['median_views'] or 0)) >= a.min_views]

    if a.cmd == 'list':
        rows.sort(key=lambda r: -int(float(r['median_views'] or 0)))
        for i, r in enumerate(rows, 1):
            print(f"{i:3d}. {r['name'][:30]:<30} {r['language'][:11]:<11} {r['niche'][:22]:<22} "
                  f"{fmt(r['median_views']):>6} views  {fmt(r['subscribers']):>6} subs  {r['url']}")
        print(f'\n{len(rows)} channels')
    elif a.cmd == 'videos':
        targets = [r['handle'] for r in rows] if a.target == 'all' else [a.target]
        for h in targets:
            v = fetch_videos(h, a.limit)
            p = save_videos(h, v)
            longv = [x for x in v if x['minutes'] >= a.min_minutes]
            print(f'✅ {h}: {len(v)} videos ({len(longv)} >= {a.min_minutes:.0f} min) -> {os.path.relpath(p)}')
            if a.target == 'all':
                time.sleep(2)
    elif a.cmd == 'top':
        p = os.path.join(VIDEOS, a.target.lstrip('@').lower() + '.csv')
        if not os.path.exists(p):
            save_videos(a.target, fetch_videos(a.target, a.limit))
        v = [x for x in csv.DictReader(open(p, encoding='utf8')) if float(x['minutes'] or 0) >= a.min_minutes]
        v.sort(key=lambda x: -int(float(x['views'] or 0)))
        for x in v[:a.n]:
            print(f"{fmt(x['views']):>6}  {float(x['minutes']):6.1f} min  {x['id']}  {x['title'][:80]}")


if __name__ == '__main__':
    main()
