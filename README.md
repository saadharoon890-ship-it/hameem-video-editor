# Hameem Quran Competition: video editor

Every 15 minutes GitHub picks up new recitation videos from the competition website and makes 3 copies:

| File | Size | For |
|---|---|---|
| youtube.mp4 | 1920×1080 (16:9) | YouTube long video |
| vertical.mp4 | 1080×1920 (9:16) | TikTok, Instagram Reels, Facebook Reels |
| feed.mp4 | 1080×1350 (4:5) | Instagram and Facebook posts |

The whole recitation is always visible. Empty space is filled with a soft blurred copy of the video.
The copies go back to the website, and the Google Drive script moves them into **Hameem Competition - Edited**.

- Colour: `presets/color.txt`
- Audio: `presets/audio.txt` (empty = untouched)
- Name and logo overlay: put transparent PNGs `branding/youtube.png`, `branding/vertical.png`, `branding/feed.png`

No videos, names or phone numbers are ever stored in this repository.
Secret: `EDIT_KEY` (from the website team). Optional `SITE` to use another address.
