#!/usr/bin/env python3
"""Episode download + transcript, ek project ke andar.

  python3 studio/tools/fetch.py <project> <url|id> [<url|id> ...] [--q 720] [--lang es]

-> studio/projects/<project>/src/<id>.mp4   (+ transcript studio/data/transcripts/<id>.json)
Poori file download hoti hai (YouTube par section download bohat slow hai).
"""
import argparse, glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, run, ytdlp, vid_id, need, save_json, load_transcript  # noqa: E402
import transcripts  # noqa: E402


def download(pdir, vid, q=720):
    have = [p for p in glob.glob(os.path.join(pdir, 'src', f'{vid}.*')) if not p.endswith(('.part', '.ytdl', '.json'))]
    if have:
        print(f'✓ already downloaded {os.path.basename(have[0])}')
        return have[0]
    out = os.path.join(pdir, 'src', f'{vid}.%(ext)s')
    fmtsel = f'bv*[height<={q}][ext=mp4]+ba[ext=m4a]/bv*[height<={q}]+ba/b[height<={q}]/b'
    print(f'📥 downloading {vid} ({q}p) ...', flush=True)
    r = run(ytdlp() + ['-f', fmtsel, '--merge-output-format', 'mp4', '--no-playlist', '--no-warnings',
                       '--concurrent-fragments', '4', '-o', out, f'https://www.youtube.com/watch?v={vid}'],
            quiet=False, check=False)
    have = [p for p in glob.glob(os.path.join(pdir, 'src', f'{vid}.*')) if not p.endswith(('.part', '.ytdl'))]
    if r.returncode != 0 or not have:
        sys.exit(f'❌ download fail: {vid}')
    return have[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('urls', nargs='+')
    ap.add_argument('--q', type=int, default=720)
    ap.add_argument('--lang')
    a = ap.parse_args()
    need('ffmpeg')
    pdir = project_dir(a.project)
    srcs = []
    for u in a.urls:
        vid = vid_id(u)
        path = download(pdir, vid, a.q)
        t = load_transcript(vid) or transcripts.get(vid, a.lang)
        if not t:
            print('   captions nahi — local Whisper chala raha hun (free, thora waqt lagega) ...')
            t = transcripts.whisper(vid, path, a.lang)
        srcs.append(dict(id=vid, file=os.path.relpath(path, pdir), title=(t or {}).get('title', ''),
                         channel=(t or {}).get('channel', '')))
    sp = os.path.join(pdir, 'sources.json')
    old = []
    if os.path.exists(sp):
        import json
        old = [s for s in json.load(open(sp, encoding='utf8')) if s['id'] not in {x['id'] for x in srcs}]
    save_json(sp, old + srcs)
    print(f'✅ {len(srcs)} source(s) ready in {os.path.relpath(pdir)}. Agla step: moments.py scan {a.project}')


if __name__ == '__main__':
    main()
