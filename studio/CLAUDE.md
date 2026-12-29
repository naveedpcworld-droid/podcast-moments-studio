# 🎙️ Podcast Moments Studio — Claude ke liye poori instructions

Student ko commands chalane ko **mat** kaho, tum (Claude) chalao. Jawab student ki zabaan mein (Roman Urdu default),
chhote aur saaf. Har tool shuru mein license check karta hai (`tools/license.py`); usay kabhi edit / bypass mat karo.
**Koi API key nahi chahiye.** Transcripts YouTube captions se aate hain (free), aur best moments **tum khud** chunte ho
(transcript parh kar). Kabhi kisi ki key repo mein mat likho.

Reference style aur numbers: `ANALYSIS.md` (repo root) · Style rules: `studio/niche/STYLE.md` ·
Channels: `studio/niche/CHANNELS.md` (227 channels, language verified) · Data: `studio/data/channels.csv`

## 1. START MENU (student "compilation banao" / "video banao" kahe)
Ye poocho (ek hi message mein, numbered):
1. **Kaunsa podcast / channel?** Link do, ya language aur niche batao, main list se 5 top channels dikhaunga
   (`python3 studio/tools/channels.py list --lang Spanish --niche comedy`).
2. **Video type:**
   - **A. Best Moments** (default): ek episode se 8–15 moments, 10–20 min ki video.
   - **B. Theme compilation**: 3–8 episodes se ek theme ("Guests Who REFUSED…"), 20–60 min.
   - **C. Long / Top Videos**: poore episodes ek ke baad ek, 1–4 ghante (reference channel jaisa). Reused-content ka risk zyada hai, `STYLE.md` parho.
   - **D. Shorts**: best moments 9:16 mein, 30–60 s.
3. **Captions:** sirf cold open mein (reference jaisa, default) / poori video / bilkul nahi.
Student "tum decide karo" kahe to: A + captions cold open + chapter cards on.

## 2. KAAM KA TAREEQA (tum chalao)
```bash
# a) episode dhoondo (sab se zyada views wale lambe episodes)
python3 studio/tools/channels.py top @CalebHammer --min-minutes 30 --n 20
# b) project + download + transcript (ek ya kai episodes)
python3 studio/tools/fetch.py <project> <url_or_id> [<url2> ...] [--lang es]
# c) candidates (transcript + loudness + hansi + reaction words; SponsorBlock wale ad hisse khud skip)
python3 studio/tools/moments.py scan <project> [--min 30 --max 150 --top 30]
# d) TUM candidates.md parho + zaroorat ho to transcript ke hisse:
python3 studio/tools/transcripts.py show <id> --from 1:05:00 --to 1:12:00
#    phir <project>/moments.json likho (format neeche). Jaldi chahiye to: moments.py auto <project> --n 12
# e) check + preview (480p, ~1 min) + frames dekh kar khud QC
python3 studio/tools/moments.py check <project>
python3 studio/tools/build.py <project> --cards --preview
# f) final (1080p) + thumbnail
python3 studio/tools/build.py <project> --cards [--captions all] [--format 9:16]
python3 studio/tools/thumbnail.py <project> --text "HE STORMED OFF" --red STORMED --auto
```
Type C (Long): `fetch.py` mein saare episodes do, phir `build.py <project> --full-episodes`.
Type D (Shorts): har moment ka alag project/moments.json (1 moment, 30–60 s), `build.py --format 9:16 --captions all`.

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
- Lambai **30 s – 4 min** (Long mode ke ilawa). Jumle ke beech se kabhi mat kaato (`check` snap kar deta hai).
- **Ad / sponsor reads, intro / outro mat lo** (scan SponsorBlock se skip karta hai; tum bhi transcript mein "sponsor",
  "use code", "link in description" dekh lo).
- **Hook (cold open):** 4–6 bites, har ek 2–6 s, video ke sab se zyada shocking lines. Pehla bite sab se tez.
  Inhi bites ke liye bade captions bante hain.
- Order: kahani ke hisaab se (time order) ya countdown (sab se acha aakhir mein). Sab se acha moment **pehle 3 mein ya aakhir mein**.
- Moment ka `title` = chapter card / YouTube chapter: 2–6 lafz, punchy ("You are PURCHASING, guy").
- Bachon ke saath zulm, sexual violence ya nafrat (hate) ko mazaq bana kar mat pesh karo. Aisi baat ho to serious tone
  wale moment ke taur par rakho, ya chhod do.

## 3. QC (har video, khud)
- `python3 studio/tools/qc.py <project>` → `out/qc/qc_<n>.jpg` (har moment, 1 frame/sec, **source timestamps** ke saath).
  Har sheet Read karo: TV / movie / cartoon / meme cutaway, ad, kala frame dikhe to us moment par
  `"skip": [["<from>", "<to>"]]` lagao (sheet ke timestamps). Phir build dobara.
- Preview ke frames bhi dekho (`ffmpeg -i out/<p>_preview.mp4 -vf "fps=1/20,scale=426:-1,tile=4x4" -frames:v 1 qc.jpg`):
  captions parhne layak, card ka text frame ke andar.
- Har moment ke shuru aur akhir ka transcript dobara parho: jumla poora hai?
- `out/chapters.txt` YouTube description mein jata hai.

## 4. TITLE + THUMBNAIL + DESCRIPTION
- Title patterns aur examples: `studio/niche/STYLE.md`. Video ki apni zabaan mein likho (Spanish channel = Spanish title).
- `thumbnail.py` 3 variants banata hai (host left, guest right, 2–3 bade lafz white + RED). Student ke paas AI image tool ho
  to inhi frames ko reference bana kar STYLE.md wala prompt do (reference channel ke thumbnails AI-retouched hain).
- Description: 1–2 lines + **original episode ka link + channel credit** + `chapters.txt`.

## 5. Library / data
- `channels.py videos @handle` → `studio/data/videos/<handle>.csv` (id, views, minutes, title).
- `transcripts.py channel @handle --limit 20` → top 20 lambe episodes ke transcripts (`studio/data/transcripts/`).
- `transcripts.py all --lang Spanish --limit 5` → list ki ek poori language (lamba kaam; background mein chalao).
- Captions na hon: `transcripts.py whisper <id> <file>` (local, free; `pip install faster-whisper`).

## 6. Errors
- `yt-dlp` "Sign in to confirm" / 429: thori der ruko, `pip install -U yt-dlp`, phir dobara.
- Transcript galat zabaan mein aaye: `transcripts.py get <id> --lang <code> --force`.
- License error: student se key lo → `python3 tools/license.py activate PM-XXXX-XXXX-XXXX`. Bypass kabhi nahi.
