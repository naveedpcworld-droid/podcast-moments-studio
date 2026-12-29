#!/usr/bin/env python3
"""Har podcast channel ka APNA style — thumbnails + titles (har channel alag hai: Matan alag, Caleb alag ...).

  python3 studio/tools/channel_style.py @matanevenoff            # top + latest thumbnails sheet + titles
      -> studio/niche/styles/<handle>/sheet.jpg, top_01.jpg ..., titles.txt
  python3 studio/tools/channel_style.py @matanevenoff --show     # profile (agar likha ja chuka) dikhao

Phir Claude sheet.jpg + titles.txt DEKH kar studio/niche/styles/<handle>.md likhta hai (format: _TEMPLATE.md):
thumbnail layout, fonts, rang, text ka andaaz, closest T01-T10, PROMPT_NOTES (ChatGPT ke liye 1-2 jumle), title patterns,
editing template suggestion. thumbnail.py make --channel @handle us profile + channel ka apna top thumbnail (style reference)
ChatGPT ko deta hai -> har channel ka thumbnail us channel jaisa.
"""
import argparse, csv, os, sys, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import STUDIO, VIDEOS  # noqa: E402
import channels as ch  # noqa: E402

STYLES = os.path.join(STUDIO, 'niche', 'styles')
UA = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/130 Safari/537.36'}


def slug(handle):
    return handle.lstrip('@').lower()


def thumb(vid, out):
    for q in ('maxresdefault', 'sddefault', 'hqdefault'):
        try:
            b = urllib.request.urlopen(urllib.request.Request(f'https://i.ytimg.com/vi/{vid}/{q}.jpg', headers=UA),
                                       timeout=20).read()
            if len(b) > 5000:
                open(out, 'wb').write(b)
                return True
        except Exception:
            continue
    return False


def build(handle, n_top=12, n_new=6, min_minutes=8):
    p = os.path.join(VIDEOS, slug(handle) + '.csv')
    if not os.path.exists(p):
        ch.save_videos(handle, ch.fetch_videos(handle, 150))
    rows = [r for r in csv.DictReader(open(p, encoding='utf8')) if float(r.get('minutes') or 0) >= min_minutes]
    if not rows:
        sys.exit(f'❌ {handle}: lambi videos nahi mili')
    top = sorted(rows, key=lambda r: -int(float(r['views'] or 0)))[:n_top]
    new = [r for r in rows if r not in top][:n_new]            # csv order = newest first
    d = os.path.join(STYLES, slug(handle))
    os.makedirs(d, exist_ok=True)
    from PIL import Image, ImageDraw
    tiles, lines = [], []
    for tag, group in (('top', top), ('new', new)):
        for k, r in enumerate(group, 1):
            f = os.path.join(d, f'{tag}_{k:02d}.jpg')
            if os.path.exists(f) or thumb(r['id'], f):
                tiles.append((f, f"{tag}{k} {ch.fmt(r['views'])}"))
            lines.append(f"[{tag}{k}] {ch.fmt(r['views']):>6}  {float(r['minutes']):6.1f}m  {r['title']}")
    cols, tw = 6, 320
    th = 180
    sheet = Image.new('RGB', (cols * tw, ((len(tiles) + cols - 1) // cols) * (th + 18)), 'black')
    for i, (f, lab) in enumerate(tiles):
        im = Image.open(f).convert('RGB').resize((tw, th))
        x, y = (i % cols) * tw, (i // cols) * (th + 18)
        sheet.paste(im, (x, y + 18))
        ImageDraw.Draw(sheet).text((x + 4, y + 3), lab, fill='yellow')
    sheet.save(os.path.join(d, 'sheet.jpg'), quality=85)
    open(os.path.join(d, 'titles.txt'), 'w', encoding='utf8').write(f'# {handle}\n' + '\n'.join(lines) + '\n')
    print(f'✅ {handle}: {len(tiles)} thumbnails -> {os.path.relpath(os.path.join(d, "sheet.jpg"))}  + titles.txt')
    print(f'   Ab sheet.jpg + titles.txt dekh kar studio/niche/styles/{slug(handle)}.md likho (_TEMPLATE.md jaisa).')


def profile(handle):
    p = os.path.join(STYLES, slug(handle) + '.md')
    return open(p, encoding='utf8').read() if os.path.exists(p) else ''


def prompt_notes(handle):
    for ln in profile(handle).splitlines():
        if ln.startswith('PROMPT_NOTES:'):
            return ln.split(':', 1)[1].strip()
    return ''


def style_ref(handle):
    d = os.path.join(STYLES, slug(handle))
    pick = [ln.split(':', 1)[1].strip() for ln in profile(handle).splitlines() if ln.startswith('STYLE_REF:')]
    for f in pick + ['top_01.jpg', 'top_02.jpg', 'new_01.jpg']:
        if os.path.exists(os.path.join(d, f)):
            return os.path.join(d, f)
    return ''


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('handle')
    ap.add_argument('--show', action='store_true')
    ap.add_argument('--top', type=int, default=12)
    a = ap.parse_args()
    if a.show:
        print(profile(a.handle) or '(profile abhi nahi likha)')
    else:
        build(a.handle, a.top)
