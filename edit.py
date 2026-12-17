#!/usr/bin/env python3
"""Hameem Quran Competition: make 3 platform copies of one recitation video.

    python3 edit.py input.mp4 out_dir/

Writes out_dir/youtube.mp4 (1920x1080), out_dir/vertical.mp4 (1080x1920, TikTok + Reels)
and out_dir/feed.mp4 (1080x1350, Instagram and Facebook posts).
    python3 edit.py input.mp4 out_dir/ "name" "city" "institution"   (tags optional)

Colour: presets/color.txt. Audio is never changed.
3 s intro and 4 s outro (logo, competition name, share and follow). Hameem logo on the whole video.
12 s after the recitation starts, a bar with the name (Riq'a) and city (Nastaliq) slides in for 7 s,
then a bar with the institution. Theme "dark" (navy) or "light" (ivory) from the website.
"""
import math, os, re, shutil, subprocess, sys

import branding

HERE = os.path.dirname(os.path.abspath(__file__))
FORMATS = {"youtube": (1920, 1080), "vertical": (1080, 1920), "feed": (1080, 1350)}


def preset(name):
    p = os.path.join(HERE, "presets", name)
    if not os.path.exists(p):
        return ""
    lines = [l.strip() for l in open(p, encoding="utf-8") if l.strip() and not l.strip().startswith("#")]
    return ",".join(lines)


def has_audio(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                          "-of", "csv=p=0", src], capture_output=True, text=True).stdout
    return bool(out.strip())


def speech_start(src):
    """Seconds until the recitation starts (first sound after any silence at the beginning)."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-t", "40", "-i", src, "-af", "silencedetect=noise=-38dB:d=0.4",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    first = re.search(r"silence_start: ([\d.]+)", r)
    if not first or float(first.group(1)) > 0.3:
        return 0.0
    end = re.search(r"silence_end: ([\d.]+)", r)
    return float(end.group(1)) if end else 0.0


def source_size(src):
    """Width and height of the picture as shown (phone rotation taken into account)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:stream_side_data=rotation:stream_tags=rotate", "-of", "json", src],
                         capture_output=True, text=True).stdout
    import json
    st = (json.loads(out or "{}").get("streams") or [{}])[0]
    w, h = st.get("width", 1080), st.get("height", 1920)
    rot = 0
    for sd in st.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    rot = rot or int((st.get("tags") or {}).get("rotate", 0) or 0)
    return (h, w) if abs(rot) % 180 == 90 else (w, h)


def picture_rect(src_wh, W, H):
    """Where the recitation sits inside the W x H frame: (x, y, w, h)."""
    sw, sh = src_wh
    k = min(W / sw, H / sh)
    fw, fh = int(sw * k), int(sh * k)
    return (W - fw) // 2, (H - fh) // 2, fw, fh


def duration(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 180.0


def anim(idx, t0, length, x, y, w, side, W):
    """Filter for a name tag: glides a short way in from its side while fading in, stays, then fades out."""
    p = f"min(1,max(0,(t-{t0:.2f})/{SLIDE}))"
    off = f"(1-{p})*(1-{p})*(1-{p})"
    dist = int(w * 0.12)
    xe = f"{x}+{off}*{dist}" if side == "right" else f"{x}-{off}*{dist}"
    pre = (f"[{idx}:v]format=rgba,fade=t=in:st=0:d={SLIDE}:alpha=1,"
           f"fade=t=out:st={length - FADE_OUT:.2f}:d={FADE_OUT}:alpha=1,setpts=PTS-STARTPTS+{t0:.2f}/TB")
    return pre, f"overlay=x='{xe}':y={y}:eof_action=pass:eval=frame"


SLIDE, FADE_OUT = 0.7, 0.6
TAG_DELAY = 12.0     # seconds after the recitation starts
TAG1_LEN, GAP, TAG2_LEN = 7.0, 1.0, 7.0


INTRO_S, OUTRO_S = 3.0, 4.0
CARD_CACHE = os.path.join(HERE, ".cards")


def typing_sound(path, times, seconds, rate=48000):
    """Soft keyboard clicks at the given times (made here, no outside sound files). Only used in the outro."""
    import random, struct, wave
    random.seed(7)
    buf = [0.0] * int(seconds * rate)
    for t in times:
        start = int(t * rate) + random.randint(-150, 150)
        n = int(0.035 * rate)
        amp = 0.32 + random.random() * 0.12
        tone = 1800 + random.random() * 900
        for i in range(n):
            if 0 <= start + i < len(buf):
                env = math.exp(-i / (rate * 0.004))
                buf[start + i] += amp * env * (0.65 * (random.random() * 2 - 1) + 0.35 * math.sin(2 * math.pi * tone * i / rate))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<hh", v, v) for v in (int(max(-1, min(1, x)) * 32767) for x in buf)))


def card_clip(kind, fmt, theme):
    """Intro/outro clip for one format and theme, with a silent track. Made once, then reused."""
    W, H = FORMATS[fmt]
    os.makedirs(CARD_CACHE, exist_ok=True)
    out = os.path.join(CARD_CACHE, f"{kind}-{fmt}-{theme}.mp4")
    if os.path.exists(out):
        return out
    rows, secs = (branding.INTRO, INTRO_S) if kind == "intro" else (branding.OUTRO, OUTRO_S)
    typing = kind == "outro"
    if typing:
        snd = out + ".wav"
        typing_sound(snd, branding.type_times(rows), secs)
        audio_in = ["-i", snd]
    else:
        audio_in = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", "30", "-i", "-", *audio_in,
                          "-t", f"{secs}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "192k", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for fr in branding.card_frames(W, H, rows, theme, secs, typing=typing):
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("card render failed")
    os.replace(out + ".tmp.mp4", out)
    return out


def build(src, out_dir, info=None, theme="dark"):
    """info: {"name", "city", "institution"}. theme: "dark" (navy) or "light" (ivory)."""
    info = info or {}
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(out_dir, "_gfx")
    os.makedirs(work, exist_ok=True)
    color = preset("color.txt") or "null"
    dur = duration(src)
    src_wh = source_size(src)
    t1 = speech_start(src) + TAG_DELAY
    if t1 + TAG1_LEN > dur:
        t1 = max(0.0, min(dur * 0.3, dur - TAG1_LEN - 1))
    t2 = t1 + TAG1_LEN + GAP
    names = list(FORMATS)
    inputs = ["-i", src]
    audio_ok = has_audio(src)
    if not audio_ok:
        inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    g = [f"[0:v]{color},fps=30,format=yuv420p,split={len(names)}" + "".join(f"[s{i}]" for i in range(len(names)))]
    asrc = "0:a:0" if audio_ok else "1:a"
    # The voice is never changed. It is only put in the common 48 kHz stereo format so the intro and outro can join it.
    g.append(f"[{asrc}]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit={len(names)}"
             + "".join(f"[ma{i}]" for i in range(len(names))))

    def add_input(path, loop_len=None):
        idx = sum(1 for a in inputs if a == "-i")
        if loop_len:
            inputs.extend(["-loop", "1", "-framerate", "30", "-t", f"{loop_len:.2f}"])
        inputs.extend(["-i", path])
        return idx

    for i, n in enumerate(names):
        W, H = FORMATS[n]
        g.append(f"[s{i}]split[b{i}][f{i}]")
        g.append(f"[b{i}]scale={W//4}:{H//4}:force_original_aspect_ratio=increase,crop={W//4}:{H//4},"
                 f"boxblur=10:2,eq=brightness=-0.08,scale={W}:{H}[bg{i}]")
        g.append(f"[f{i}]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg{i}]")
        g.append(f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,setsar=1[c{i}]")
        cur = f"c{i}"
        rect = picture_rect(src_wh, W, H)
        lx, ly, lpat = branding.logo_anim(rect, os.path.join(work, f"{n}-logo"))
        li = sum(1 for a_ in inputs if a_ == "-i")
        inputs.extend(["-stream_loop", "-1", "-framerate", "30", "-i", lpat])
        g.append(f"[{li}:v]format=rgba,trim=duration={dur:.3f},fade=t=in:st=0.3:d=0.8:alpha=1[lg{i}]")
        g.append(f"[{cur}][lg{i}]overlay={lx}:{ly}:eof_action=pass[l{i}]")
        cur = f"l{i}"
        tags = []
        if info.get("name"):
            tags.append((t1, TAG1_LEN, info["name"], info.get("city") or None, "name"))
        if info.get("institution"):
            tags.append((t2 if tags else t1, TAG2_LEN, info["institution"], None, "sub"))
        for k, (t0, ln, a, b, st) in enumerate(tags):
            if t0 + 1 > dur:
                continue
            p = os.path.join(work, f"{n}-tag{k}.png")
            x, y, w, side = branding.tag(rect, a, b, p, theme, st)
            ti = add_input(p, ln)
            pre, ov = anim(ti, t0, ln, x, y, w, side, W)
            g.append(f"{pre}[tg{i}{k}]")
            g.append(f"[{cur}][tg{i}{k}]{ov}[t{i}{k}]")
            cur = f"t{i}{k}"
        g.append(f"[{cur}]trim=duration={dur:.3f},setpts=PTS-STARTPTS[mv{i}]")
        g.append(f"[ma{i}]atrim=duration={dur:.3f},asetpts=PTS-STARTPTS[mab{i}]")
        ii = add_input(card_clip("intro", n, theme))
        oi = add_input(card_clip("outro", n, theme))
        for tag_, idx in (("iv", ii), ("ov", oi)):
            g.append(f"[{idx}:v]fps=30,format=yuv420p,setsar=1[{tag_}{i}]")
        g.append(f"[{ii}:a]aformat=sample_fmts=fltp:channel_layouts=stereo[ia{i}]")
        g.append(f"[{oi}:a]aformat=sample_fmts=fltp:channel_layouts=stereo[oa{i}]")
        g.append(f"[iv{i}][ia{i}][mv{i}][mab{i}][ov{i}][oa{i}]concat=n=3:v=1:a=1[v{i}][a{i}]")
    total = dur + INTRO_S + OUTRO_S
    # Keep every copy under the website's 95 MB limit, whatever the length (smaller also helps the Drive copy).
    maxrate_k = int(min(4000, 85 * 8 * 1024 / max(total, 1) - 200))
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(g)]
    for i, n in enumerate(names):
        cmd += ["-map", f"[v{i}]", "-map", f"[a{i}]", "-c:a", "aac", "-b:a", "192k",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", f"{maxrate_k}k",
                "-bufsize", f"{maxrate_k}k", "-profile:v", "high", "-movflags", "+faststart",
                os.path.join(out_dir, n + ".mp4")]
    subprocess.run(cmd, check=True)
    shutil.rmtree(work, ignore_errors=True)
    return {n: os.path.join(out_dir, n + ".mp4") for n in names}


if __name__ == "__main__":
    info = dict(zip(["name", "city", "institution"], sys.argv[3:6]))
    theme = os.environ.get("THEME", "dark")
    for n, p in build(sys.argv[1], sys.argv[2], info, theme).items():
        print(n, os.path.getsize(p) // 1024, "KB")
