#!/usr/bin/env python3
"""Gaaliyan / slang — captions mein pakadna (starred: F*CK, B*TCH) + thumbnail ke liye slang lines ka bank.

  python3 studio/tools/slang.py --count               # bank mein kitni lines
  python3 studio/tools/slang.py --n 10 [--sub money]  # random starred lines (thumbnail text)
  python3 studio/tools/slang.py --star "shut the fuck up bitch"

Sirf aam gaaliyan (fuck, shit, bitch, bastard, ass ...) — nasli / mazhabi / jinsi-shanakht wale slurs KABHI nahi.
Screen par hamesha STARRED (F*CK) — YouTube aur thumbnails ke liye.
"""
import argparse, random, re

# word (regex, lowercase) -> starred display. Order matters (longer first).
SWEARS = [
    (r'motherf\w*', 'MOTHERF*CKER'), (r'bullshit\w*', 'B*LLSH*T'), (r'horseshit', 'H*RSESH*T'),
    (r'f+u+c+k+\w*', None), (r'fuk\w*|effing|frick\w*', None), (r'sh[i1]t\w*', None), (r'b[i1]tch\w*', None),
    (r'bastard\w*', 'B*STARD'), (r'asshole\w*', 'A**HOLE'), (r'dumbass\w*', 'DUMB*SS'), (r'jackass\w*', 'JACK*SS'),
    (r'smartass\w*', 'SMART*SS'), (r'badass\w*', 'BAD*SS'), (r'ass(es)?', 'A**'), (r'dick\w*', None), (r'prick\w*', 'PR*CK'),
    (r'goddamn\w*', 'GODD*MN'), (r'damn\w*', None), (r'piss\w*', None), (r'cunt\w*', 'C*NT'), (r'pussy', 'P*SSY'),
    (r'douche\w*', 'D*UCHE'), (r'wtf', 'WTF'), (r'stfu', 'STFU'),
    # es / pt / de / it
    (r'put[ao]s?', None), (r'mierda', 'M*ERDA'), (r'pendej[oa]s?', 'P*NDEJO'), (r'cabr[oó]n\w*', 'C*BRÓN'),
    (r'verga', 'V*RGA'), (r'ching\w+', None), (r'pinche', 'P*NCHE'), (r'carajo', 'C*RAJO'), (r'joder', 'J*DER'),
    (r'co[ñn]o', 'C*ÑO'), (r'porra', 'P*RRA'), (r'caralho', 'C*RALHO'), (r'merda', 'M*RDA'), (r'foda\w*', None),
    (r'schei(ss|ß)e?\w*', 'SCH**SSE'), (r'arschloch', 'ARSCHL*CH'), (r'verdammt', 'VERD*MMT'),
    (r'cazz\w+', None), (r'stronz\w+', None), (r'vaffanculo', 'VAFFANC*LO'), (r'merda', 'M*RDA'),
]
SWRX = [(re.compile(rf'^{p}$', re.I), d) for p, d in SWEARS]
KNOWN = ['fucking', 'fucked', 'fucker', 'fuck', 'shitty', 'shit', 'bitches', 'bitch', 'asshole', 'ass', 'damn',
         'dick', 'bastard', 'bullshit', 'motherfucker', 'pussy', 'cunt', 'goddamn', 'fucks', 'dumbass']
CENSORED = re.compile(r'^\[\s*_+\s*\]$|^\[__\]$')       # YouTube auto-captions: "[ __ ]"
VOW = 'AEIOUÁÉÍÓÚÄÖÜ'


def star(word):
    """'fucking' -> 'F*CKING', 'shit' -> 'SH*T'. Non-swear: None."""
    w = re.sub(r"[^\w'*]", '', word)
    if not w:
        return None
    if re.fullmatch(r"[A-Za-z]{1,3}\*+[A-Za-z]*", w):      # Whisper khud censor karta hai: "f***ing", "F**K"
        rx = re.compile('^' + re.escape(w.lower()).replace(r'\*', '.') + '$')
        for full in KNOWN:
            if rx.match(full):
                return star(full)
        return w.upper()
    for rx, disp in SWRX:
        if rx.match(w):
            if disp:
                return disp
            u = w.upper()
            for i, ch in enumerate(u):
                if i > 0 and ch in VOW:
                    return u[:i] + '*' + u[i + 1:]
            return u[0] + '*' * (len(u) - 1)
    return None


def is_swear(word):
    return bool(star(word)) or bool(CENSORED.match(word.strip()))


def star_text(text):
    """Pure jumle mein gaaliyan starred (baqi waisa hi)."""
    out = []
    for tok in text.split():
        core = re.sub(r"^[^\w]+|[^\w]+$", '', tok)
        s = star(core) if core else None
        out.append(tok.replace(core, s if tok.isupper() or True else s.lower()) if s else tok)
    return ' '.join(out)


# ---- thumbnail slang bank (podcast / roast / money / dating / comedy) ----
NOUN = ['B*TCH', 'B*STARD', 'A**HOLE', 'D*CKHEAD', 'DUMB*SS', 'JACK*SS', 'PR*CK', 'CLOWN', 'LOSER', 'SH*THEAD']
EX = ['F*CK', 'SH*T', 'D*MN', 'HOLY SH*T', 'OH SH*T', 'WHAT THE F*CK', 'B*LLSH*T', 'GODD*MN']
ADV = ['F*CKING', 'D*MN', 'GODD*MN', 'MOTHERF*CKING']
G_NOUN = ['YOU {N}!', 'SHUT UP, {N}!', 'GET OUT, {N}!', 'YOU LYING {N}!', 'NICE TRY, {N}!', "YOU'RE A {N}!",
          'SIT DOWN, {N}!', 'WHO RAISED YOU, {N}?', 'BYE, {N}!', 'LISTEN TO ME, {N}!', 'YOU BROKE {N}!',
          'GROW UP, {N}!', 'NOT TODAY, {N}!', 'GET A JOB, {N}!', 'YOU SPOILED {N}!']
G_EX = ['{E}!', 'OH {E}!', '{E}, NO!', '{E}... SHE LIED!', '{E}, HE LIED!', '{E}, I QUIT!', '{E}, THAT HURT!',
        '{E}, WE ARE DONE!', '{E}, NOT AGAIN!', '{E} YOU!']
G_ADV = ["YOU'RE {A} BROKE!", 'ARE YOU {A} SERIOUS?', 'SHUT THE {A} DOOR!', 'GET THE {A} OUT!', 'THIS IS {A} INSANE!',
         "I'M {A} DONE!", 'YOU {A} IDIOT!', "I DON'T {A} CARE!", 'STOP {A} LYING!', 'GROW THE {A} UP!',
         'WHO THE {A} ARE YOU?', 'THAT IS {A} CRAZY!', 'GET A {A} JOB!', 'NOT MY {A} FAULT!', 'SO {A} STUPID!',
         'PAY YOUR {A} BILLS!', 'WHAT THE {A} WAS THAT?', 'YOU {A} CHEATED!', 'THAT IS {A} DISGUSTING!']
SUB = {
    'money': ["$90K IN {A} DEBT?!", 'YOU SPENT IT ON {A} WHAT?', 'CANCEL THE {A} CARD!', 'STOP BUYING {A} STARBUCKS!',
              'YOUR CREDIT SCORE IS {A} 400!', 'YOU OWE {A} EVERYONE!', 'SELL THE {A} CAR!', 'ZERO {A} SAVINGS!'],
    'dating': ['SHE CHEATED, {E}!', "HE'S A {A} RED FLAG!", 'BLOCK HIS {A} NUMBER!', 'YOU DATED HIM?! {E}!',
               'SHE WANTS HIS {A} MONEY!', 'GOLD DIGGER {N}!', 'POP THE {A} BALLOON!'],
    'roast': ['ROASTED, {N}!', 'THAT WAS {A} BRUTAL!', 'HE DESTROYED HIM, {E}!', 'NO {A} MERCY!', 'CALL AN {A} AMBULANCE!'],
    'comedy': ["I'M {A} DYING!", 'WHO SAID THAT?! {E}!', 'BRO WHAT THE {A} HELL?', 'THAT IS {A} HILARIOUS!'],
    'debate': ['YOU LOST, {N}!', 'FACTS DON\'T {A} CARE!', 'PROVE IT, {N}!', 'THAT IS {A} WRONG!', 'HE GOT {A} OWNED!'],
}


def bank(sub=None):
    out = set()
    out.update(p.format(N=n) for p in G_NOUN for n in NOUN)
    out.update(p.format(E=e) for p in G_EX for e in EX)
    out.update(p.format(A=a) for p in G_ADV for a in ADV)
    for k, L in SUB.items():
        if sub and k != sub:
            continue
        for p in L:
            for a in ADV:
                for e in EX[:4]:
                    for n in NOUN[:5]:
                        out.add(p.format(A=a, E=e, N=n))
    return sorted(x for x in out if '*' in x and len(x.split()) <= 7)


def pick(sub=None, n=6, avoid=()):
    r = random.SystemRandom()
    S = [x for x in bank(sub) if x not in avoid]
    return r.sample(S, min(n, len(S)))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--sub', choices=list(SUB))
    ap.add_argument('--n', type=int, default=10)
    ap.add_argument('--count', action='store_true')
    ap.add_argument('--star')
    a = ap.parse_args()
    if a.star:
        print(star_text(a.star))
    elif a.count:
        print('total lines:', len(bank()), ' | ' + ' '.join(f'{k}:{len(bank(k))}' for k in SUB))
    else:
        print('\n'.join(pick(a.sub, a.n)))
