# Updates

## v1.3 (2026-12-30) — Download kabhi nahi atakta
- `studio/tools/download.py`: 7 tareeqe khud ek ke baad ek (yt-dlp normal, doosre player clients, kam quality, browser login, EGO Lite login, Apify, archive.org), phir student file khud rakhe.
- `download.py test <id>`: kaun sa tareeqa chalta hai, bina download.
- Login hamesha SPARE Google account se (main account nahi).

## v1.2 — 2026-12-29
- Channels: 355 (130 new), Hindi/Urdu/Punjabi/Saraiki removed. New: Chinese, Russian, French, Polish, Swedish, Dutch, Turkish,
  Czech, Romanian, Greek, Danish, Finnish + more Japanese, Korean, Spanish, Portuguese, English. Language checked on each
  channel's YouTube about page with EGO Lite.
- **EGO Lite browser** is now the main data source: transcripts (YouTube "Show transcript" panel), channel video lists, about pages
  (`studio/tools/ego.py`). yt-dlp is the fallback (and still downloads the videos).

## v1.1 — 2026-12-29
- 10 editing templates (P01–P10). Highlights teaser ("IN THIS VIDEO") in P02/P03/P04/P05/P06/P09/P10.
- Slang: real swears via local Whisper (YouTube hides them as `[ __ ]`), shown starred (F*CK, B*TCH); red slang pop; bleep template.
- Thumbnails now made with ChatGPT (`thumbnail-gpt/`): 10 crazy templates (T01–T10), always starred slang text.
- Captions: anton / karaoke / box / clean. Shorts 9:16 blur-fill. `qc.py` catches TV/movie cutaways → `skip`.

## v1.0 — 2026-12-29
- First version: channel list (227, Hindi excluded, language verified), video lists, transcripts (YouTube captions,
  Whisper fallback), moments scanner (loudness + laughter + reaction words + SponsorBlock ad skip), builder
  (cold open + captions, chapter cards, 16:9 / 9:16, long full-episode mode), thumbnail maker, PM- license.
