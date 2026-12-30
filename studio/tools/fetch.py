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


def download(pdir, vid, q=720, browser=None):
    """Saare download tareeqe ek ke baad ek (download.py)."""
    import download as dl
    return dl.download(pdir, vid, q, browser)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('urls', nargs='+')
    ap.add_argument('--q', type=int, default=720)
    ap.add_argument('--lang')
    ap.add_argument('--browser', help='chrome|firefox|safari|edge|brave|ego — spare account login se download')
    a = ap.parse_args()
    need('ffmpeg')
    pdir = project_dir(a.project)
    srcs = []
    for u in a.urls:
        vid = vid_id(u)
        path = download(pdir, vid, a.q, a.browser)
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
