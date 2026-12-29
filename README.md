# Podcast Moments Studio

Long podcast episodes → **1 hour+ best-moments compilation videos** (reference: @CalebHammerTopVideos). Runs on the
student's own PC with Claude Code + Python + ffmpeg. No API keys.

| Step | Tool |
|---|---|
| Channel list (355, language-verified via EGO Lite about pages; no Hindi/Urdu/Punjabi/Saraiki) | `studio/data/channels.csv`, `studio/niche/CHANNELS.md`, `channels.py list` |
| Video list per channel | `channels.py videos @handle` / `channels.py top @handle` |
| Transcripts | **EGO Lite browser** (`ego.py`, YouTube "Show transcript" panel) → yt-dlp → Whisper fallback |
| Download episode(s) | `fetch.py <project> <url>...` |
| Find best moments | `moments.py scan` (transcript + loudness + laughter + SponsorBlock) → Claude writes `moments.json` |
| Build video | `build.py --template P01..P10` (highlights teaser, 4 caption styles, slang pop, bleep, countdown, 9:16) |
| QC (cutaways) | `qc.py` frame sheets with source timestamps → `skip` ranges |
| Slang | `slang.py` (starred swears, ~400-line thumbnail bank); Whisper recovers real swears behind YouTube's `[ __ ]` |
| Channel style | `channel_style.py @handle` → that channel's own thumbnail sheet + titles → profile `studio/niche/styles/<handle>.md` (18 done) |
| Thumbnail | `thumbnail.py --channel @handle` → ChatGPT (`thumbnail-gpt/`, student's own account), 10 templates T01–T10 |

Docs: `START-HERE.md` (students) · `CLAUDE.md` + `studio/CLAUDE.md` (Claude) · `ANALYSIS.md` (reference channel) ·
`studio/niche/STYLE.md` · `UPDATES.md`.
License: `tools/license.py` (PM- keys, one key = one PC).
