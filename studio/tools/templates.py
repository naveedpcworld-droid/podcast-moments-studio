#!/usr/bin/env python3
"""Editing templates — har video alag dikhe (1000 student ek hi podcast banayen to bhi). Poster: studio/templates/EDIT-TEMPLATES.jpg

  python3 studio/tools/templates.py            # list
  python3 studio/tools/build.py <project> --template P03

Features:
  opening    : 'none' | 'coldopen' (reference: bites + bade captions) | 'highlights' ("IN THIS VIDEO" teaser:
               4-6 sab se garam lines, white flash, label, slang pop — poori video mein kya hoga)
  captions   : 'off' | 'hook' (sirf opening) | 'all'
  cap_style  : 'anton' (1-2 lafz, ek laal) | 'karaoke' (lafz ba lafz peela) | 'box' (kaale box mein) | 'clean' (5 lafz safed)
  slang_pop  : gaali boli jaye to screen ke beech bada starred lafz pop (F*CK OFF!) — laal, halka ghooma hua
  bleep      : gaali par beep + captions starred (advertiser-friendly)
  cards      : 'off' | 'chapter' | 'countdown' (#10 ... #1) | 'lowerthird' (chhota title box poore moment par)
  flash      : har moment white flash se shuru
  format     : '16:9' | '9:16' (blur-fill)
"""
TEMPLATES = {
    'P01': dict(name='Raw (reference)', opening='coldopen', captions='hook', cap_style='anton', slang_pop=False,
                bleep=False, cards='off', flash=False, format='16:9',
                about='Bilkul reference channel jaisa: cold open + hard cuts, aur kuch nahi.'),
    'P02': dict(name='Highlights + Chapters', opening='highlights', captions='hook', cap_style='anton', slang_pop=True,
                bleep=False, cards='chapter', flash=False, format='16:9',
                about='"IN THIS VIDEO" highlights (gaaliyan pop), phir chapter cards ke saath moments.'),
    'P03': dict(name='Slang Pop', opening='highlights', captions='all', cap_style='anton', slang_pop=True,
                bleep=False, cards='chapter', flash=False, format='16:9',
                about='Highlights + poori video mein bade captions; har gaali bada laal starred pop.'),
    'P04': dict(name='Countdown', opening='highlights', captions='hook', cap_style='anton', slang_pop=True,
                bleep=False, cards='countdown', flash=True, format='16:9',
                about='Top-N countdown (#10 ... #1), highlights opening, white flash.'),
    'P05': dict(name='Karaoke Yellow', opening='highlights', captions='all', cap_style='karaoke', slang_pop=True,
                bleep=False, cards='chapter', flash=False, format='16:9',
                about='Lafz ba lafz peele captions (bola gaya lafz peela), highlights opening.'),
    'P06': dict(name='Bleep Safe', opening='highlights', captions='all', cap_style='box', slang_pop=True,
                bleep=True, cards='chapter', flash=False, format='16:9',
                about='Gaaliyon par BEEP + starred captions (ads ke liye mehfooz), box captions.'),
    'P07': dict(name='Lower Third', opening='none', captions='off', cap_style='clean', slang_pop=False,
                bleep=False, cards='lowerthird', flash=False, format='16:9',
                about='Seedha shuru, har moment par chhota title box (lower third). Saaf, lambi videos ke liye.'),
    'P08': dict(name='Shorts Vertical', opening='none', captions='all', cap_style='karaoke', slang_pop=True,
                bleep=False, cards='off', flash=False, format='9:16',
                about='9:16 blur-fill, peele karaoke captions, slang pop. Ek moment = ek Short.'),
    'P09': dict(name='Clean Doc', opening='highlights', captions='all', cap_style='clean', slang_pop=True,
                bleep=False, cards='chapter', flash=False, format='16:9',
                about='Highlights + halke safed captions (5 lafz) + chapter cards.'),
    'P10': dict(name='Fast Flash', opening='highlights', captions='all', cap_style='box', slang_pop=True,
                bleep=False, cards='off', flash=True, format='16:9',
                about='Highlights, har moment white flash se, box captions, slang pop — tez energy.'),
}


def get(tid):
    t = TEMPLATES.get((tid or 'P01').upper())
    if not t:
        raise SystemExit(f"❌ template {tid} nahi. Chalao: python3 studio/tools/templates.py")
    return dict(t, id=tid.upper())


if __name__ == '__main__':
    for k, t in TEMPLATES.items():
        print(f"{k}  {t['name']:<22} opening={t['opening']:<10} captions={t['captions']:<4} style={t['cap_style']:<7} "
              f"slang_pop={'Y' if t['slang_pop'] else '-'} bleep={'Y' if t['bleep'] else '-'} cards={t['cards']:<10} "
              f"{t['format']}\n     {t['about']}")
