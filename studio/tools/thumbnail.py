#!/usr/bin/env python3
"""Reference-style thumbnail (1280x720): 2 chehre (host left, guest right) + neeche 2-3 bade lafz, white + RED.

  python3 studio/tools/thumbnail.py <project> --text "THE WORST GUESTS" [--red WORST] [--at 12:10 --at 1:08:55]
  python3 studio/tools/thumbnail.py <project> --text "HE STORMED OFF" --auto        # moments/hook se khud frames

--at  = source video ke timestamps (pehla = left/host, doosra = right/guest). --src <id> agar project mein kai sources hon.
Output: <project>/out/thumb_<n>.jpg  (3 variants). Zyada "AI-retouched" look chahiye to inhi frames ko apne
image tool (ChatGPT/Gemini) mein reference bana kar STYLE.md wala thumbnail prompt do.
"""
import argparse, json, os, sys

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import project_dir, parse_t, run, font_path, need  # noqa: E402

TW, TH = 1280, 720


def grab(src, t, out):
    run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{t:.2f}', '-i', src, '-frames:v', '1', '-q:v', '2', out])
    return out


YUNET = 'https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx'


def _yunet():
    """YuNet face model (MIT, 230 KB) — pehli dafa khud download, studio/templates/.models/ mein."""
    import urllib.request
    from common import STUDIO
    p = os.path.join(STUDIO, 'templates', '.models', 'yunet.onnx')
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        urllib.request.urlretrieve(YUNET, p + '.part')
        os.replace(p + '.part', p)
    return p


def faces(img):
    """Chehre [(x, y, w, h)], bade pehle. YuNet > Haar > [] (phir center crop)."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        return []
    a = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
    try:
        det = cv2.FaceDetectorYN.create(_yunet(), '', (a.shape[1], a.shape[0]), 0.75)
        _, fs = det.detect(a)
        out = [tuple(int(v) for v in f[:4]) for f in (fs if fs is not None else [])]
    except Exception:
        try:
            casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            g = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
            out = [tuple(map(int, f)) for f in casc.detectMultiScale(g, 1.1, 6, minSize=(g.shape[0] // 8,) * 2)]
        except Exception:
            return []
    return sorted([f for f in out if f[3] > a.shape[0] / 12], key=lambda f: -f[2] * f[3])


def sharpness(path):
    try:
        import cv2
        return cv2.Laplacian(cv2.imread(path, 0), cv2.CV_64F).var()
    except Exception:
        return 0


def face_crop(img, w, h, side, zoom=2.3):
    """Chehre ke gird w:h crop (chehra upar-beech mein, bada)."""
    from PIL import Image
    fs = faces(img)
    W, H = img.size
    if fs:
        # side='left' -> left-most of the 2 biggest, 'right' -> right-most
        top2 = sorted(fs[:2], key=lambda f: f[0])
        x, y, fw, fh = top2[0] if side == 'left' else top2[-1]
        ch = min(H, int(fh * zoom))
        cw = int(ch * w / h)
        cx, cy = x + fw // 2, y + int(fh * 0.85)
    else:
        ch, cw = H, int(H * w / h)
        cx, cy = (W // 4 if side == 'left' else 3 * W // 4), H // 2
    l = max(0, min(W - cw, cx - cw // 2))
    t = max(0, min(H - ch, cy - ch // 2))
    return img.crop((l, t, l + cw, t + ch)).resize((w, h), Image.LANCZOS)


def compose(left, right, text, red, out, variant):
    from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
    base = Image.new('RGB', (TW, TH), (10, 6, 6))
    z = {1: 2.3, 2: 1.8, 3: 2.9}[variant]          # 1 normal · 2 tight close-up · 3 wide
    L = face_crop(left, TW // 2 + 60, TH, 'left', z)
    R = face_crop(right, TW // 2 + 60, TH, 'right', z)
    for im in (L, R):
        im = ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.25)).enhance(1.15)
    L = ImageEnhance.Sharpness(ImageEnhance.Contrast(L).enhance(1.15)).enhance(1.6)
    R = ImageEnhance.Sharpness(ImageEnhance.Contrast(R).enhance(1.15)).enhance(1.6)
    base.paste(L, (-60 if variant != 2 else -20, 0))
    mask = Image.linear_gradient('L').rotate(90).resize((220, TH))     # soft seam
    Rm = Image.new('L', R.size, 255)
    Rm.paste(mask, (0, 0))
    base.paste(R, (TW // 2 - 60, 0), Rm)
    # dark warm vignette + bottom gradient for text
    vig = Image.new('L', (TW, TH), 0)
    d = ImageDraw.Draw(vig)
    d.ellipse((-TW * 0.25, -TH * 0.35, TW * 1.25, TH * 1.2), fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    tint = (40, 8, 0) if variant == 1 else (0, 0, 0)
    base = Image.composite(base, Image.new('RGB', (TW, TH), tint), vig)
    grad = Image.linear_gradient('L').resize((TW, TH)).point(lambda v: max(0, v - 110) * 2)
    base = Image.composite(Image.new('RGB', (TW, TH), (0, 0, 0)), base, grad)
    dr = ImageDraw.Draw(base)
    fp = font_path()
    words = text.upper().split()
    reds = {w.upper() for w in (red or '').split()} or {max(words, key=len)}
    size = 190
    while size > 60:
        f = ImageFont.truetype(fp, size) if fp else ImageFont.load_default()
        tw = dr.textlength(' '.join(words), font=f)
        if tw <= TW * 0.94:
            break
        size -= 8
    x = (TW - tw) / 2
    y = TH - size * 1.18
    for w in words:
        col = (235, 25, 25) if w.strip('!?.,') in reds else (255, 255, 255)
        dr.text((x, y), w, font=f, fill=col, stroke_width=max(4, size // 22), stroke_fill=(0, 0, 0))
        x += dr.textlength(w + ' ', font=f)
    base.save(out, quality=92)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--text', required=True)
    ap.add_argument('--red')
    ap.add_argument('--at', action='append', default=[])
    ap.add_argument('--src')
    ap.add_argument('--auto', action='store_true')
    a = ap.parse_args()
    need('ffmpeg')
    from PIL import Image
    pdir = project_dir(a.project)
    srcs = {s['id']: os.path.join(pdir, s['file']) for s in json.load(open(os.path.join(pdir, 'sources.json')))}
    sid = a.src or next(iter(srcs))
    tmp = os.path.join(pdir, 'out', '_thumbframes')
    os.makedirs(tmp, exist_ok=True)
    times = [parse_t(t) for t in a.at]
    if a.auto or len(times) < 2:
        m = json.load(open(os.path.join(pdir, 'moments.json'), encoding='utf8'))
        cand = [parse_t(x['start']) + k for x in (m.get('hook', []) + m.get('moments', [])) if x['src'] == sid
                for k in (0.5, 2.0, 4.0)]
        scored = []
        for i, t in enumerate(cand[:40]):
            p = grab(srcs[sid], t, os.path.join(tmp, f'c{i}.jpg'))
            fs = faces(Image.open(p).convert('RGB'))
            if fs:
                scored.append((fs[0][2] * sharpness(p) ** 0.3, t, fs[0][0] < Image.open(p).size[0] / 2))
        scored.sort(reverse=True)
        lefts = [t for _, t, isl in scored if isl] or [t for _, t, _ in scored]
        rights = [t for _, t, isl in scored if not isl] or [t for _, t, _ in scored[1:]]
        times = (times + lefts[:1] + rights[:1])[:2] if (lefts and rights) else (times + [cand[0], cand[-1]])[:2]
    L = Image.open(grab(srcs[sid], times[0], os.path.join(tmp, 'L.jpg'))).convert('RGB')
    R = Image.open(grab(srcs[sid], times[1], os.path.join(tmp, 'R.jpg'))).convert('RGB')
    for v in (1, 2, 3):
        o = compose(L, R, a.text, a.red, os.path.join(pdir, 'out', f'thumb_{v}.jpg'), v)
        print('SAVED', os.path.relpath(o))


if __name__ == '__main__':
    main()
