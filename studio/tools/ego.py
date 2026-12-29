#!/usr/bin/env python3
"""EGO Lite browser se YouTube data (owner rule: transcripts + video lists + about — sab EGO Lite se).
Asli browser = YouTube ka block / token masla nahi. Install: tools/ego (CHECK-MY-PC.py batata hai).

  python3 studio/tools/ego.py transcript <url|id>          # "Show transcript" panel -> studio/data/transcripts/<id>.json/.txt
  python3 studio/tools/ego.py videos @CalebHammer [--max 200]   # channel ki /videos list (scroll) -> studio/data/videos/<h>.csv
  python3 studio/tools/ego.py about @CalebHammer           # about panel: description, country, subs, recent titles (zabaan check)

transcripts.py / channels.py khud pehle EGO Lite try karte hain (na ho to yt-dlp).
"""
import json, os, re, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
SPACE = 'podcast moments studio'
MARK = '@@PMJSON@@'

PRE = """
const NAME = %s;
const entry = (await listTaskSpaces()).find((s) => s.name === NAME);
const task = !entry ? await createTaskSpace(NAME)
  : entry.ownership === 'user' ? await claimTaskSpace(NAME)
  : entry.ownership === 'agentDelegatedToUser' ? await takeOverTaskSpace(NAME)
  : await useTaskSpace(NAME);
const page = task.page('p1');
let OUT = null;
try {
""" % json.dumps(SPACE)
POST = """
} catch (e) { OUT = {error: String(e && e.message || e)}; }
console.log('%s' + JSON.stringify(OUT));
await task.finish({ keep: [] });
""" % MARK


def available():
    return bool(shutil.which('ego-browser') or os.path.exists(os.path.expanduser('~/.local/bin/ego-browser')))


def _bin():
    return shutil.which('ego-browser') or os.path.expanduser('~/.local/bin/ego-browser')


def run_js(body, timeout=300):
    if not available():
        raise RuntimeError('EGO Lite nahi mila (CHECK-MY-PC.py --fix ya tools/ego installer)')
    p = subprocess.run([_bin(), 'nodejs'], input=PRE + body + POST, capture_output=True, text=True, timeout=timeout)
    out = (p.stdout or '') + '\n' + (p.stderr or '')        # ego-browser kabhi STDERR par likhta hai
    for ln in out.splitlines():
        if ln.startswith(MARK):
            r = json.loads(ln[len(MARK):])
            if isinstance(r, dict) and r.get('error'):
                raise RuntimeError(r['error'])
            return r
    raise RuntimeError('EGO Lite se jawab nahi: ' + out.strip()[-400:])


# ------------------------------------------------------------------ transcript
JS_TRANSCRIPT = r"""
await page.goto('https://www.youtube.com/watch?v=' + VID);
const meta = await page.evaluate(() => {
  const pr = window.ytInitialPlayerResponse || {}; const vd = pr.videoDetails || {};
  const mf = ((pr.microformat || {}).playerMicroformatRenderer) || {};
  const ptr = ((pr.captions || {}).playerCaptionsTracklistRenderer) || {};
  const ct = ptr.captionTracks || [];
  const tracks = ct.map(t => t.languageCode + (t.kind ? '-' + t.kind : ''));
  const di = ((ptr.audioTracks || [])[0] || {}).defaultCaptionTrackIndex;
  const deflang = (ct[di !== undefined ? di : 0] || {}).languageCode || '';
  return {title: vd.title, channel: vd.author, channel_id: vd.channelId, duration: +vd.lengthSeconds || 0,
          views: +vd.viewCount || 0, upload_date: (mf.uploadDate || '').slice(0, 10).replace(/-/g, ''), tracks, deflang};
});
await page.evaluate(() => { const b = document.querySelector('tp-yt-paper-button#expand, #description-inline-expander #expand'); if (b) b.click(); });
let ok = true;
try {
  await page.waitForFunction(() => [...document.querySelectorAll('button')].some(b => /transcript/i.test((b.innerText || '') + (b.getAttribute('aria-label') || ''))), undefined, { timeout: 15000 });
} catch (e) { ok = false; }
if (!ok) { OUT = Object.assign(meta, {segments: [], note: 'no transcript button'}); }
else {
  await page.evaluate(() => { const b = [...document.querySelectorAll('button')].find(b => /transcript/i.test((b.innerText || '') + (b.getAttribute('aria-label') || ''))); b && b.click(); });
  await page.waitForFunction(() => document.querySelectorAll('transcript-segment-view-model, ytd-transcript-segment-renderer').length > 0, undefined, { timeout: 30000 });
  if (LANG) {   // optional: footer language menu
    await page.evaluate((lang) => {
      const dd = document.querySelector('ytd-transcript-footer-renderer yt-dropdown-menu, ytd-transcript-footer-renderer tp-yt-paper-dropdown-menu');
      if (!dd) return; dd.click();
      const it = [...document.querySelectorAll('tp-yt-paper-item, yt-list-item-view-model')].find(x => (x.innerText || '').toLowerCase().includes(lang));
      it && it.click();
    }, LANG);
  }
  OUT = await page.evaluate(() => {
    const segs = [...document.querySelectorAll('transcript-segment-view-model, ytd-transcript-segment-renderer')].map(e => {
      const ts = (e.querySelector('.ytwTranscriptSegmentViewModelTimestamp, .segment-timestamp') || {}).innerText || '';
      const tx = (e.querySelector('span[role=text], .segment-text') || {}).innerText || '';
      return [ts.trim(), tx.replace(/\u00a0/g, ' ').trim()];
    }).filter(s => s[0] && s[1]);
    const foot = (document.querySelector('ytd-transcript-footer-renderer') || {}).innerText || '';
    return {segments: segs, track: foot.trim().slice(0, 60)};
  });
  OUT = Object.assign(meta, OUT);
}
"""


def _ts(s):
    sec = 0.0
    for part in s.split(':'):
        sec = sec * 60 + float(part)
    return sec


def transcript(vid, lang=None):
    """-> (words, meta) — panel segments ko lafzon mein baant kar (har segment ke andar barabar waqt)."""
    from common import vid_id
    vid = vid_id(vid)
    r = run_js(f'const VID = {json.dumps(vid)}; const LANG = {json.dumps((lang or "").lower())};\n' + JS_TRANSCRIPT)
    segs = [(_ts(t), x) for t, x in r.get('segments', [])]
    words = []
    for i, (t, x) in enumerate(segs):
        end = segs[i + 1][0] if i + 1 < len(segs) else t + max(2.0, len(x.split()) * 0.35)
        toks = x.replace('\n', ' ').split()
        step = (end - t) / max(1, len(toks))
        for k, w in enumerate(toks):
            words.append({'s': round(t + k * step, 2), 'e': round(t + (k + 1) * step, 2), 'w': w})
    track = r.get('track', '')
    lg = lang or r.get('deflang') or next((x.split('-')[0] for x in r.get('tracks', []) if x.endswith('-asr')), '') or ''
    meta = dict(title=r.get('title'), channel=r.get('channel'), channel_id=r.get('channel_id'), duration=r.get('duration'),
                views=r.get('views'), upload_date=r.get('upload_date'), lang=lg, source='ego:' + (track or 'panel'))
    return words, meta


# ------------------------------------------------------------------ channel videos
JS_VIDEOS = r"""
await page.goto('https://www.youtube.com/' + H + '/' + TAB);
for (let i = 0; i < 40; i++) {
  const n = await page.evaluate(() => document.querySelectorAll('ytd-rich-item-renderer').length);
  if (n >= MAX) break;
  await page.evaluate(() => window.scrollBy(0, 20000));
  try { await page.waitForFunction((n) => document.querySelectorAll('ytd-rich-item-renderer').length > n, n, { timeout: 6000 }); }
  catch (e) { break; }
}
OUT = await page.evaluate(() => [...document.querySelectorAll('ytd-rich-item-renderer')].map(e => {
  const a = e.querySelector('a[href*="watch?v="]');
  const href = a ? a.getAttribute('href') : '';
  const m = href.match(/v=([\w-]{11})/);
  const lines = (e.innerText || '').split('\n').map(x => x.trim()).filter(Boolean);
  return {id: m ? m[1] : '', lines};
}).filter(x => x.id));
"""


def _num(s):
    m = re.search(r'(\d[\d.,]*)\s*([KMB]|thousand|million|billion)?', s or '', re.I)
    if not m:
        return 0
    mult = {'k': 1e3, 'thousand': 1e3, 'm': 1e6, 'million': 1e6, 'b': 1e9, 'billion': 1e9}.get((m.group(2) or '').lower(), 1)
    return int(float(m.group(1).replace(',', '')) * mult)


def videos(handle, mx=200):
    h = handle if handle.startswith('@') else '@' + handle
    out, seen = [], set()
    for tab in ('videos', 'streams'):
        try:
            r = run_js(f'const H = {json.dumps(h)}; const TAB = {json.dumps(tab)}; const MAX = {int(mx)};\n' + JS_VIDEOS)
        except RuntimeError:
            continue
        for x in r:
            if x['id'] in seen:
                continue
            seen.add(x['id'])
            L = x.get('lines', [])
            ln = next((l for l in L if re.fullmatch(r'(\d+:)?\d+:\d\d', l)), '')
            rest = [l for l in L if l != ln and not re.fullmatch(r'(LIVE|NEW|SHORTS|Streamed .*|Premiered .*|\d+ (watching|waiting))', l, re.I)]
            title = next((l for l in rest if not re.fullmatch(r'[\d.,]+\s*[KMB]?( views?)?|.*\bago|No views', l, re.I)), '')
            vl = next((l for l in rest if l != title and re.fullmatch(r'[\d.,]+\s*[KMB]?( views?)?', l, re.I)), '')
            views, mins = _num(vl), round(_ts(ln) / 60, 1) if ln else 0
            out.append(dict(id=x['id'], views=views, minutes=mins, title=title, tab=tab,
                            url=f"https://www.youtube.com/watch?v={x['id']}"))
    return out


# ------------------------------------------------------------------ about (zabaan check)
JS_ABOUT = r"""
await page.goto('https://www.youtube.com/' + H + '/about');
try { await page.waitForFunction(() => document.querySelector('ytd-about-channel-renderer, #about-container'), undefined, { timeout: 15000 }); } catch (e) {}
const about = await page.evaluate(() => ((document.querySelector('ytd-about-channel-renderer, #about-container') || {}).innerText || '').slice(0, 3000));
const head = await page.evaluate(() => ({title: document.title, og: (document.querySelector('meta[property="og:description"]') || {}).content || '',
  keywords: (document.querySelector('meta[name="keywords"]') || {}).content || ''}));
await page.goto('https://www.youtube.com/' + H + '/videos');
const titles = await page.evaluate(() => [...document.querySelectorAll('ytd-rich-item-renderer')].slice(0, 12).map(e => ((e.innerText || '').split('\n').map(x => x.trim()).filter(x => x && !/^(\d+:)?\d+:\d\d$/.test(x))[0] || '')));
OUT = Object.assign(head, {about, titles});
"""


def about(handle):
    h = handle if handle.startswith('@') else '@' + handle
    r = run_js(f'const H = {json.dumps(h)};\n' + JS_ABOUT)
    r['subscribers'] = next((_num(l) for l in r.get('about', '').splitlines() if 'subscriber' in l.lower()), 0)
    info = r.get('about', '').split('More info', 1)[-1].splitlines()
    r['country'] = next((l.strip() for l in info if l.strip() and not re.search(
        r'youtube\.com|joined|subscriber|videos|views|email|share channel|report user', l, re.I)), '')
    return r


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['transcript', 'videos', 'about'])
    ap.add_argument('target')
    ap.add_argument('--max', type=int, default=200)
    ap.add_argument('--lang')
    a = ap.parse_args()
    if a.cmd == 'transcript':
        import transcripts
        words, meta = transcript(a.target, a.lang)
        from common import vid_id
        obj = transcripts.save(vid_id(a.target), words, meta)
        print(f"✅ {obj['id']}  {len(obj['segments'])} lines, {len(words)} words  [{meta['lang']}/{meta['source']}]  {meta['title']}")
    elif a.cmd == 'videos':
        import channels
        v = videos(a.target, a.max)
        p = channels.save_videos(a.target, v)
        print(f'✅ {a.target}: {len(v)} videos -> {os.path.relpath(p)}')
    else:
        r = about(a.target)
        print(json.dumps({k: r[k] for k in ('title', 'country', 'subscribers', 'og', 'keywords', 'titles')},
                         ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
