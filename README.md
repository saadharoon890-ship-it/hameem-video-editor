# Hameem Quran Competition: video editor

Every 15 minutes GitHub picks up new recitation videos from the competition website and makes 3 copies:

| File | Size | For |
|---|---|---|
| youtube.mp4 | 1920×1080 (16:9) | YouTube long video |
| vertical.mp4 | 1080×1920 (9:16) | TikTok, Instagram Reels, Facebook Reels |
| feed.mp4 | 1080×1350 (4:5) | Instagram and Facebook posts |

The whole recitation is always visible. Empty space is filled with a soft blurred copy of the video.
The copies go back to the website, and the Google Drive script moves them into **Hameem Competition - Edited**.

- Colour: `presets/color.txt` (gentle enhancement)
- Audio: never changed
- Hameem logo (`branding/logo.png`) on the whole video, top right
- 12 seconds after the recitation starts, a gold and navy tag slides in with the child's name and city (7 s),
  then a second tag with the institution (7 s). Urdu names use Noto Nastaliq Urdu, English names use Cinzel.
- Layout and timing: `branding.py` (`LAYOUT`) and `edit.py` (`TAG_DELAY`, `TAG1_LEN`, `TAG2_LEN`)

No videos, names or phone numbers are ever stored in this repository.
Secret: `EDIT_KEY` (from the website team). Optional `SITE` to use another address.
