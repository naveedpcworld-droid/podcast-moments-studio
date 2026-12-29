#!/usr/bin/env python3
"""channels.csv -> studio/niche/CHANNELS.md (language-wise tables). channels.csv badlo to dobara chalao."""
import csv, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, STUDIO  # noqa: E402


def fmt(n):
    n = int(float(n or 0))
    return f'{n / 1e6:.1f}M' if n >= 1e6 else f'{n / 1e3:.0f}K' if n >= 1e3 else str(n)


rows = list(csv.DictReader(open(os.path.join(DATA, 'channels.csv'), encoding='utf8')))
by = defaultdict(list)
for r in rows:
    by[r['language']].append(r)
order = ['English', 'Spanish', 'Portuguese', 'Chinese (Mandarin)', 'Chinese (Cantonese)', 'Russian', 'Japanese', 'Korean', 'Italian', 'German', 'French', 'Polish', 'Swedish']
langs = [l for l in order if l in by] + sorted(l for l in by if l not in order)
md = ['# Podcast channels — source list for best-moments compilations\n',
      f'{len(rows)} channels. Hindi, Urdu, Punjabi and Saraiki channels are left out on purpose (owner rule). Language was checked for every channel from its '
      'YouTube about page (description words, country, keywords, and titles where needed), not guessed from the name.',
      '"Avg views" = median views of the channel\'s recent long videos (about the last 10–20).',
      'Same data as `studio/data/channels.csv`. Rebuild with `python3 studio/tools/channels_md.py`.\n',
      '**Before you clip any channel, check its clip policy.** Some shows welcome clip channels, while others claim or strike them.\n',
      '| Language | Channels |', '|---|---|'] + [f'| {l} | {len(by[l])} |' for l in langs]
for l in langs:
    md.append(f'\n## {l} ({len(by[l])})\n')
    md.append('| # | Channel | Niche | Subscribers | Avg views | What it is |')
    md.append('|---|---|---|---|---|---|')
    for i, r in enumerate(sorted(by[l], key=lambda r: -int(float(r['median_views'] or 0))), 1):
        md.append(f"| {i} | [{r['name']}]({r['url']}) | {r['niche']} | {fmt(r['subscribers'])} | {fmt(r['median_views'])} | "
                  f"{r['what'].replace('|', '/')} |")
open(os.path.join(STUDIO, 'niche', 'CHANNELS.md'), 'w', encoding='utf8').write('\n'.join(md) + '\n')
print('✅ studio/niche/CHANNELS.md', len(rows))
