# Podcast Moments Studio

Long podcast episodes → **best-moments compilation videos** (reference: @CalebHammerTopVideos). Runs on the
student's own PC with Claude Code + Python + ffmpeg. No API keys.

| Step | Tool |
|---|---|
| Channel list (227, language-verified) | `studio/data/channels.csv`, `studio/niche/CHANNELS.md`, `channels.py list` |
| Video list per channel | `channels.py videos @handle` / `channels.py top @handle` |
| Transcripts with word timings | `transcripts.py get/channel/all/whisper` |
| Download episode(s) | `fetch.py <project> <url>...` |
| Find best moments | `moments.py scan` (transcript + loudness + laughter + SponsorBlock) → Claude writes `moments.json` |
| Build video | `build.py` (cold open with captions, optional chapter cards, 16:9 / 9:16, −14 LUFS, chapters.txt) |
| Thumbnail | `thumbnail.py` |

Docs: `START-HERE.md` (students) · `CLAUDE.md` + `studio/CLAUDE.md` (Claude) · `ANALYSIS.md` (reference channel) ·
`studio/niche/STYLE.md` · `UPDATES.md`.
License: `tools/license.py` (PM- keys, one key = one PC).
