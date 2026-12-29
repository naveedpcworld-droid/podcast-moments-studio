#!/usr/bin/env python3
"""QC sheets: har moment ke frames (1 frame/sec) SOURCE timestamps ke saath -> Claude dekh kar cutaways / ads pakde.

  python3 studio/tools/qc.py <project> [--fps 1] [--only 3,7]
-> <project>/out/qc/qc_<n>.jpg   (Read karo; TV/movie/cartoon/meme clip dikhe to moments.json mein
   us moment par  "skip": [["<from>", "<to>"]]  lagao, phir build dobara.)
"""
import argparse, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, parse_t, run, font_path, ts_short  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--fps', type=float, default=1.0)
    ap.add_argument('--only')
    a = ap.parse_args()
    pdir = project_dir(a.project)
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in json.load(open(os.path.join(pdir, 'sources.json')))}
    m = json.load(open(os.path.join(pdir, 'moments.json'), encoding='utf8'))
    out = os.path.join(pdir, 'out', 'qc')
    os.makedirs(out, exist_ok=True)
    only = {int(x) for x in a.only.split(',')} if a.only else None
    fp = font_path().replace('\\', '/').replace(':', '\\:')
    items = [('hook', i, x) for i, x in enumerate(m.get('hook', []), 1)] + \
            [('m', i, x) for i, x in enumerate(m.get('moments', []), 1)]
    for kind, i, x in items:
        if only and (kind != 'm' or i not in only):
            continue
        s, e = parse_t(x['start']), parse_t(x['end'])
        n = max(1, int((e - s) * a.fps))
        cols = 10
        rows = (n + cols - 1) // cols
        name = f'qc_{i:02d}.jpg' if kind == 'm' else f'qc_hook{i}.jpg'
        dt = f"drawtext=fontfile='{fp}':text='%{{pts\\:hms\\:{s:.2f}}}':x=4:y=4:fontsize=20:fontcolor=yellow:box=1:boxcolor=black" \
            if fp else 'null'
        run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{s:.2f}', '-i', srcs[x['src']], '-t', f'{e - s:.2f}',
             '-vf', f'trim=duration={e - s:.2f},fps={a.fps},scale=256:-1,{dt},tile={cols}x{rows}', '-frames:v', '1', os.path.join(out, name)])
        print(f"SAVED {os.path.relpath(os.path.join(out, name))}   {kind} {i}: {ts_short(s)}-{ts_short(e)} "
              f"{x.get('title', '')}")


if __name__ == '__main__':
    main()
