#!/usr/bin/env python3
"""Podcast Moments Studio — start menu (setup test bhi)."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, PROJECTS  # noqa: E402  (license check bhi yahin hota hai)

rows = list(csv.DictReader(open(os.path.join(DATA, 'channels.csv'), encoding='utf8')))
langs = {}
for r in rows:
    langs[r['language']] = langs.get(r['language'], 0) + 1
projects = sorted(d for d in os.listdir(PROJECTS) if os.path.isdir(os.path.join(PROJECTS, d)))
print('🎙️  PODCAST MOMENTS STUDIO\n')
print(f'Channels: {len(rows)}  (' + ', '.join(f'{k} {v}' for k, v in sorted(langs.items(), key=lambda x: -x[1])[:8]) + ' …)')
print(f'Projects: {len(projects)}' + (f"  ({', '.join(projects[-5:])})" if projects else ''))
print('''
Bas likho "compilation banao" — Claude khud plan dega:
  podcast + theme + 4-8 episodes → 1 GHANTA+ video · editing template (P01-P10) · ChatGPT thumbnail (us channel ke style mein)
  Shorts chahiye to: "shorts banao" (P08, 9:16)''')
