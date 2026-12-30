# 🎙️ Podcast Moments Studio — Claude ke liye poori instructions

Student ko commands chalane ko **mat** kaho, tum (Claude) chalao. Jawab student ki zabaan mein (Roman Urdu default),
chhote aur saaf. Har tool shuru mein license check karta hai (`tools/license.py`); usay kabhi edit / bypass mat karo.
**Koi API key nahi chahiye.** Transcripts YouTube captions se aate hain (free), aur best moments **tum khud** chunte ho
(transcript parh kar). Kabhi kisi ki key repo mein mat likho.

Reference style aur numbers: `ANALYSIS.md` (repo root) · Style rules: `studio/niche/STYLE.md` ·
Channels: `studio/niche/CHANNELS.md` (355 channels, language verified, Hindi/Urdu/Punjabi/Saraiki nahi) · Data: `studio/data/channels.csv`

## 1. START MENU — TUM KHUD SAB SUGGEST KARO (student "compilation banao" / "video banao" kahe)
**Student se sawal kam, suggestion zyada.** Pehle khud research karo, phir ek message mein poora PLAN do, student sirf "haan"
ya badlaav bole:
1. **Podcast:** student ne link diya → wohi. Warna `channels.py list --lang <student ki language> --min-views 300000` se
   3 channels suggest karo (views, niche, kyun). Jo pichle projects mein ho chuka (`studio/projects/`) woh dobara mat do.
   **Zabaan (HARD — owner):** Hindi, Urdu, Punjabi, Saraiki channels kabhi suggest nahi. English, Spanish, Portuguese,
   Chinese, Russian, Japanese, Korean, Italian, German, French, Polish, Swedish waghera.
2. **Theme (1 ghanta+):** `channels.py top @handle --min-minutes 30 --n 30` + `niche/styles/<handle>.md` ke "theme ideas"
   se ek theme chuno ("Guests Who REFUSED to Take Advice", "The Most UNHINGED Couples"), aur us theme ke **4–8 episodes**.
3. **Length (HARD — owner):** video **1 ghanta+** (60–120 min). Is ke liye 4–8 episodes, har episode se 6–12 moments
   (1–4 min each). 10–20 min wali videos sirf test ke liye; Shorts (P08) alag.
4. **Editing template:** `templates.py` / poster `studio/templates/EDIT-TEMPLATES.jpg`. Channel profile ka suggestion lo;
   pichli video wala template dobara nahi. 1 ghanta+ ke liye P02 / P04 / P07 / P09 sab se achhe (P03 / P05 bhi chalte hain).
5. **Thumbnail:** us **channel ka apna style** (har channel alag — Matan alag, Caleb alag): `niche/styles/<handle>.md`
   (na ho to section 4c se banao) + closest T-template + starred slang text. 2–3 thumbnails do.
Plan ka format: `Podcast · Theme · Episodes (links) · Length ≈ X min · Template P0x · Thumbnail T0x (+channel style) ·
3 title options`. Student "tum decide karo" kahe → seedha banao.
**Variation (HARD):** 1000 student ek hi podcast banayen to bhi video alag — template, highlights, theme, thumbnail style
aur slang text har video par badlo.

## 2. KAAM KA TAREEQA (tum chalao)
```bash
# a) episode dhoondo (sab se zyada views wale lambe episodes)
python3 studio/tools/channels.py top @CalebHammer --min-minutes 30 --n 20
# b) project + download + transcript (ek ya kai episodes)
python3 studio/tools/fetch.py <project> <url_or_id> [<url2> ...] [--lang es]
# c) candidates (transcript + loudness + hansi + reaction words; SponsorBlock wale ad hisse khud skip)
python3 studio/tools/moments.py scan <project> --min 60 --max 240 --top 25      # 1 ghanta+ (lambe moments)
# d) TUM candidates.md parho + zaroorat ho to transcript ke hisse:
python3 studio/tools/transcripts.py show <id> --from 1:05:00 --to 1:12:00
#    phir <project>/moments.json likho (format neeche). Base chahiye to: moments.py auto <project> --target 65
#    (65 min tak top moments) — phir khud parh kar kamzor moments badlo, titles likho.
# e) check + preview (480p, ~1 min) + frames dekh kar khud QC
python3 studio/tools/moments.py check <project>
python3 studio/tools/qc.py <project> --suspects                    # cutaways khud pakdo (section 3)
python3 studio/tools/build.py <project> --template P03 --preview
# f) final (1080p)
python3 studio/tools/build.py <project> --template P03
# g) thumbnail (ChatGPT) — section 4
python3 studio/tools/thumbnail.py <project> frames
python3 studio/tools/thumbnail.py <project> lines
python3 studio/tools/thumbnail.py <project> make --style T01 --ref f14 --ref f04 --text "SHUT THE F*CK UP!"
```
Type C (Long): `fetch.py` mein saare episodes do, phir `build.py <project> --full-episodes`.
Type D (Shorts): har moment ka alag project/moments.json (1 moment, 30–60 s), `build.py --template P08`.
Overrides: `--captions off|hook|all`, `--cap-style anton|karaoke|box|clean`, `--no-opening`, `--format 9:16`.

### moments.json
```json
{
  "title": "He Stormed Off Financial Audit — Best Moments",
  "hook":    [{"src": "<id>", "start": "12:10.4", "end": "12:12.9"}],
  "moments": [{"src": "<id>", "start": "1:28.4", "end": "2:08.4", "title": "Meet Molly and Riley"},
              {"src": "<id>", "start": "10:04.9", "end": "10:46.2", "title": "I pay taxes for this?",
               "skip": [["10:29.95", "10:35.1"]]}]
}
```

### Moments chunne ke RULES (HARD)
- Har moment **bina context ke samajh aaye**: set-up (sawal / situation) + payoff (roast, gussa, shock reveal, hansi,
  walk-out, ajeeb jawab). Start set-up se pehle wale jumle par, end payoff ke baad reaction tak.
- Moment ki lambai **1–4 min** (1 ghanta+ video ke liye; Shorts 30–60 s). Poori video **60 min+**. Jumle ke beech se kabhi mat kaato (`check` snap kar deta hai).
- **Ad / sponsor reads, intro / outro mat lo** (scan SponsorBlock se skip karta hai; tum bhi transcript mein "sponsor",
  "use code", "link in description" dekh lo).
- **Highlights / hook (opening):** `"hook"` mein 4–6 bites, har ek 2–6 s — poori video ki sab se garam lines
  ("is video mein kya hoga"). **2–3 bites gaali wali hon** (candidates.md mein 🔞). Pehla bite sab se tez.
  P02/P03/P04/P05/P06/P09/P10 inhein "IN THIS VIDEO" highlights banate hain (white flash + bade captions + slang pop),
  P01 cold open, P07/P08 opening nahi.
- Order: kahani ke hisaab se (time order) ya countdown (sab se acha aakhir mein). Sab se acha moment **pehle 3 mein ya aakhir mein**.
- Moment ka `title` = chapter card / YouTube chapter: 2–6 lafz, punchy ("You are PURCHASING, guy").
- Bachon ke saath zulm, sexual violence ya nafrat (hate) ko mazaq bana kar mat pesh karo. Aisi baat ho to serious tone
  wale moment ke taur par rakho, ya chhod do.

## 3. QC (har video, khud)
- **Pehle:** `python3 studio/tools/qc.py <project> --suspects` → `out/qc/suspects.jpg` + `suspects.json`: tool khud woh frames
  dhoondta hai jo episode ke studio look jaise NAHI (cartoon / movie / meme cutaway, letterbox, ad graphic). Sheet dekho; asli
  cutaway par suspects.json ka `skip` us moment mein lagao (show ke apne zoom / spreadsheet / squeeze effects theek hain).
  Ad / app graphic wala moment poora nikal do.
- Shak ho to: `python3 studio/tools/qc.py <project> --only 7` → `out/qc/qc_<n>.jpg` (1 frame/sec, **source timestamps** ke saath).
  Har sheet Read karo: TV / movie / cartoon / meme cutaway, ad, kala frame dikhe to us moment par
  `"skip": [["<from>", "<to>"]]` lagao (sheet ke timestamps). Phir build dobara.
- Preview ke frames bhi dekho (`ffmpeg -i out/<p>_preview.mp4 -vf "fps=1/20,scale=426:-1,tile=4x4" -frames:v 1 qc.jpg`):
  captions parhne layak, card ka text frame ke andar.
- Har moment ke shuru aur akhir ka transcript dobara parho: jumla poora hai?
- `out/chapters.txt` YouTube description mein jata hai.

## 3b. GAALIYAN / SLANG (owner ka HARD rule)
- YouTube auto-captions gaaliyon ko `[ __ ]` bana dete hain. `build.py` captioned clips par **local Whisper** (faster-whisper,
  free, ~6 s per minute) chala kar asli lafz nikalta hai. Screen par hamesha **STARRED**: F*CK, SH*T, B*TCH, B*STARD,
  A**HOLE, MOTHERF*CKER (es/pt/de/it bhi). Whisper na ho to `#$%!`.
- **Slang pop** (P02–P06, P08–P10): gaali boli jaye to screen ke beech bada laal starred lafz pop hota hai ("F*CK UP!").
- **Bleep** (P06): gaali par beep, captions starred — jab student ad-safe chahe.
- Captions mein gaali hamesha laal. Nasli / mazhabi / jinsi-shanakht wale slurs kabhi screen ya thumbnail par nahi.
- `python3 studio/tools/slang.py --star "<text>"` / `--n 10` (thumbnail slang bank, ~400 lines).

## 4. THUMBNAIL — ChatGPT se (HARD: local Pillow thumbnail nahi)
Tool `thumbnail-gpt/` (student ka **apna ChatGPT**, alag Chrome window). Pehli dafa: `cd thumbnail-gpt && npm install &&
node open.js` → us khuli window mein student ChatGPT login kare → "done". Aage `thumbnail.py` window khud kholta hai.
1. `thumbnail.py <p> frames` → `out/thumb/sheet.jpg` **khud dekho**: host ka gussa / disgust wala frame + guest ka shock /
   guilty wala (chehra saaf, sharp). `--at 12:10 1:08:55` = un lamhon ke frames.
2. `thumbnail.py <p> lines` → `slang_lines.txt`: **transcript ki asli gaaliyan** (starred) + slang bank. Text = 2–6 lafz,
   **hamesha starred slang** ("SHUT THE F*CK UP!", "LUCKY B*STARD", "A WHOLE A** LIE"). Normal text kabhi nahi.
3. `thumbnail.py <p> make --channel @handle --style T01..T10 --ref fNN(host) --ref fNN(guest) --text "..." [--red F*CK] [--prop "..."]`
   → ChatGPT (1–3 min) → `out/thumb/thumb_N_<style>.jpg` 1920x1080. `--style` na do = random (pichle 3 chhod kar).
   10 templates: T01 Fire Roast · T02 Red Arrow Shock · T03 Versus Crack · T04 Quote Bomb · T05 Censor Bar ·
   T06 Comic Explosion · T07 Money Disaster · T08 Disgust Zoom · T09 Triple Panel · T10 Breaking Banner.
4. Result **khud dekho**: wohi log (chehra / jins / umar)? spelling + asterisk sahi? Ghalat → `thumbnail.py <p> fix "..."`.
   2–3 alag styles bana kar student ko do.

## 4c. CHANNEL STYLE PROFILE (har naye channel par ek dafa)
```bash
python3 studio/tools/channel_style.py @handle     # -> studio/niche/styles/<handle>/sheet.jpg + titles.txt
```
`sheet.jpg` (channel ke top 12 + latest 6 thumbnails) aur `titles.txt` **khud dekho**, phir
`studio/niche/styles/<handle>.md` likho (`_TEMPLATE.md` jaisa): layout, chehre, font, rang, extras, closest T/P,
**PROMPT_NOTES** (ChatGPT ke liye 1-2 jumle), title patterns, 5 theme ideas. 18 channels ke profile pehle se bane hain
(`studio/niche/styles/*.md`). `thumbnail.py make --channel @handle` profile + channel ka top thumbnail (style reference)
ChatGPT ko deta hai.

## 4b. TITLE + DESCRIPTION
- Title patterns aur examples: `studio/niche/STYLE.md`. Video ki apni zabaan mein likho (Spanish channel = Spanish title).
- Description: 1–2 lines + **original episode ka link + channel credit** + `chapters.txt`.

## 5. Library / data — EGO Lite browser se (owner rule)
**Transcripts, channel ki video list aur about page EGO Lite browser se aate hain** (`studio/tools/ego.py`): asli browser,
YouTube block / token ka masla nahi. `transcripts.py` / `channels.py` khud pehle EGO Lite try karte hain; na mile to yt-dlp.
EGO Lite na ho to install: `sh tools/ego/install-mac.sh` (Windows: `tools\ego\install-windows.ps1`). Video download yt-dlp se.
- `python3 studio/tools/ego.py transcript <id>` · `ego.py videos @handle --max 200` · `ego.py about @handle` (zabaan check).
- `channels.py videos @handle` → `studio/data/videos/<handle>.csv` (id, views, minutes, title).
- `transcripts.py channel @handle --limit 20` → top 20 lambe episodes ke transcripts (`studio/data/transcripts/`).
- `transcripts.py all --lang Spanish --limit 5` → list ki ek poori language (lamba kaam; background mein chalao).
- Captions na hon: `transcripts.py whisper <id> <file>` (local, free; `pip install faster-whisper`).

## 6. Errors
- **Download fail / "Sign in to confirm you're not a bot" / 429** (YouTube ne is internet se downloads roke). `fetch.py`
  (andar `download.py`) **khud** saare tareeqe ek ke baad ek try karta hai — tum bas command chalao:
  1) yt-dlp normal (retry + sleep) → 2) doosre YouTube player clients (web_embedded, mweb) → 3) kam quality (480p / 360p)
  → 4) browser login (`COOKIES_BROWSER` set ho to) → 5) EGO Lite login (`COOKIES_BROWSER=ego`) → 6) Apify (student ka apna
  `APIFY_TOKEN` ho to) → 7) archive.org par wohi video → 8) student file khud rakhe.
  Kaun sa chalta hai dekhna ho: `python3 studio/tools/download.py test <id>` (kuch download nahi hota).
  **Sab fail ho to student se poocho (sirf tab):**
  a) **Browser login (sab se aasaan):** student apne browser mein **SPARE Google account** se youtube.com login kare
     (apna main account **KABHI nahi** — bohat downloads par YouTube us account ko rok sakta hai). Phir `studio/config.env` mein
     `COOKIES_BROWSER=chrome` (Mac: chrome / safari / edge / brave; **Windows: firefox** — Windows par Chrome ka login yt-dlp
     nahi parh sakta). Ya ek dafa: `fetch.py <project> <id> --browser chrome`.
  b) **EGO Lite login:** student EGO Lite mein spare account se youtube.com login kare **aur khud** `ego://flags/#allow-ego-node-cdp-cookie-reads`
     on karke EGO relaunch kare (ye flag tum on mat karo — student ki marzi). Phir `COOKIES_BROWSER=ego`. Cookies sirf download
     ke waqt `~/.pm-studio/` mein banti hain aur foran delete.
  c) **Apify:** student ke paas apna apify.com account ho to `APIFY_TOKEN=<us ka token>` `studio/config.env` mein (repo mein
     kabhi nahi; credits student ke).
  d) **File khud:** episode ki mp4 `studio/projects/<project>/src/<id>.mp4` mein (`<id>` = link ke `v=` ke baad) → wahi
     `fetch.py` dobara: file mil gayi to download skip, transcript EGO Lite se.
  Aur: `pip install -U yt-dlp`, 30–60 min ruk kar dobara, WiFi badalna / router restart. **Kabhi nahi:** bot-check todna,
  PO-token generator, IP badalne wale proxy, captcha solver. Student ko permission email waghera mat do — ye sirf download ka masla hai.
- Transcript galat zabaan mein aaye: `transcripts.py get <id> --lang <code> --force`.
- License error: student se key lo → `python3 tools/license.py activate PM-XXXX-XXXX-XXXX`. Bypass kabhi nahi.
