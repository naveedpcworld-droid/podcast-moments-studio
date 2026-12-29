#!/usr/bin/env python3
"""QC sheets: har moment ke frames (1 frame/sec) SOURCE timestamps ke saath -> Claude dekh kar cutaways / ads pakde.

  python3 studio/tools/qc.py <project> [--fps 1] [--only 3,7]
  python3 studio/tools/qc.py <project> --suspects     # 1 GHANTA+ videos: khud dhoondta hai kaunse frames studio jaise NAHI
                                                      # (cartoon / movie / meme cutaway, letterbox) -> out/qc/suspects.jpg + suspects.json
-> <project>/out/qc/qc_<n>.jpg   (Read karo; TV/movie/cartoon/meme clip dikhe to moments.json mein
   us moment par  "skip": [["<from>", "<to>"]]  lagao, phir build dobara.)
"""
import argparse, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, parse_t, run, font_path, ts_short  # noqa: E402


def _frames(path, s, d, fps, w=32, h=18, keyonly=False):
    import numpy as np
    if keyonly:      # sirf keyframes decode (poora episode reference — bohat tez)
        cmd = ['ffmpeg', '-v', 'error', '-skip_frame', 'nokey', '-i', path, '-vf', f'scale={w}:{h}', '-fps_mode', 'vfr',
               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    else:
        cmd = ['ffmpeg', '-v', 'error', '-ss', f'{s:.2f}', '-i', path, '-t', f'{d:.2f}', '-vf',
               f'fps={fps},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.run(cmd, capture_output=True)
    a = np.frombuffer(p.stdout, dtype=np.uint8)
    return a[:len(a) // (w * h * 3) * (w * h * 3)].reshape(-1, h, w, 3)


def _feat(fr):
    import numpy as np
    q = (fr // 64).reshape(len(fr), -1, 3)
    idx = q[..., 0] * 16 + q[..., 1] * 4 + q[..., 2]
    hist = np.stack([np.bincount(i, minlength=64) for i in idx]).astype(float)
    hist /= hist.sum(1, keepdims=True)
    lb = ((fr[:, :2].mean(axis=(1, 2, 3)) < 14) & (fr[:, -2:].mean(axis=(1, 2, 3)) < 14) &
          (fr[:, 6:12].mean(axis=(1, 2, 3)) > 30))
    return hist, lb


def suspects(pdir, srcs, m):
    """kNN distance to the episode's own frames: rare looks (cutaways) stand out."""
    import numpy as np
    from PIL import Image, ImageDraw
    out = os.path.join(pdir, 'out', 'qc')
    os.makedirs(out, exist_ok=True)
    refs = {}
    flagged = []
    items = [('hook', i, x) for i, x in enumerate(m.get('hook', []), 1)] + \
            [('m', i, x) for i, x in enumerate(m.get('moments', []), 1)]
    for sid, path in srcs.items():
        dur = float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path]).stdout or 0)
        refs[sid] = _feat(_frames(path, 0, dur, 0.25, keyonly=True))[0]
    for kind, i, x in items:
        s, e = parse_t(x['start']), parse_t(x['end'])
        fr = _frames(srcs[x['src']], s, e - s, 1)
        if not len(fr):
            continue
        h, lb = _feat(fr)
        R = refs[x['src']]
        d = np.abs(h[:, None, :] - R[None, :, :]).sum(-1)
        knn = np.sort(d, axis=1)[:, min(8, R.shape[0] - 1)]
        for k in range(len(fr)):
            flagged.append((float(knn[k]), bool(lb[k]), kind, i, x, s + k))
    vals = np.array([f[0] for f in flagged]) if flagged else np.array([0.0])
    med, mad = float(np.median(vals)), float(np.median(np.abs(vals - np.median(vals)))) or 0.01
    thr = med + 6 * mad
    bad = [f for f in flagged if f[0] > thr or f[1]]
    ranges = []
    for f in sorted(bad, key=lambda f: (f[2], f[3], f[5])):
        if ranges and ranges[-1]['kind'] == f[2] and ranges[-1]['n'] == f[3] and f[5] - ranges[-1]['to'] <= 1.5:
            ranges[-1]['to'] = f[5] + 1
            ranges[-1]['score'] = max(ranges[-1]['score'], f[0])
        else:
            ranges.append({'kind': f[2], 'n': f[3], 'src': f[4]['src'], 'from': f[5], 'to': f[5] + 1, 'score': f[0],
                           'letterbox': f[1], 'title': f[4].get('title', '')})
    save = [dict(r, **{'from': ts_short(r['from']), 'to': ts_short(r['to']), 'skip': [ts_short(r['from'] - 0.5),
                                                                                    ts_short(r['to'] + 0.3)]})
            for r in ranges]
    import json as _j
    _j.dump(save, open(os.path.join(out, 'suspects.json'), 'w'), indent=1)
    tiles = []
    for r in sorted(ranges, key=lambda r: -r['score'])[:36]:          # sab se mukhtalif pehle
        t = (r['from'] + r['to']) / 2
        fp_ = os.path.join(out, f"_s{len(tiles)}.jpg")
        run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', srcs[r['src']], '-frames:v', '1', '-vf', 'scale=320:-1', fp_])
        tiles.append((fp_, f"{r['kind']}{r['n']} {ts_short(r['from'])}-{ts_short(r['to'])}{' LB' if r['letterbox'] else ''}"))
    if tiles:
        cols, tw, th = 6, 320, 198
        sheet = Image.new('RGB', (cols * tw, ((len(tiles) + cols - 1) // cols) * th), 'black')
        for k, (f, lab) in enumerate(tiles):
            im = Image.open(f).convert('RGB').resize((tw, 180))
            sheet.paste(im, ((k % cols) * tw, (k // cols) * th + 18))
            ImageDraw.Draw(sheet).text(((k % cols) * tw + 4, (k // cols) * th + 3), lab, fill='yellow')
            os.remove(f)
        sheet.save(os.path.join(out, 'suspects.jpg'), quality=85)
    print(f"{len(ranges)} suspect ranges (threshold {thr:.2f}) -> {os.path.relpath(os.path.join(out, 'suspects.jpg'))} + suspects.json")
    print('Sheet DEKHO: jo frame studio ka nahi (cartoon / movie / meme) us moment par suspects.json wala "skip" lagao.')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--fps', type=float, default=1.0)
    ap.add_argument('--only')
    ap.add_argument('--suspects', action='store_true')
    a = ap.parse_args()
    pdir = project_dir(a.project)
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in json.load(open(os.path.join(pdir, 'sources.json')))}
    m = json.load(open(os.path.join(pdir, 'moments.json'), encoding='utf8'))
    if a.suspects:
        return suspects(pdir, srcs, m)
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
