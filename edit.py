#!/usr/bin/env python3
"""Hameem Quran Competition: make 3 platform copies of one recitation video.

    python3 edit.py input.mp4 out_dir/

Writes out_dir/youtube.mp4 (1920x1080), out_dir/vertical.mp4 (1080x1920, TikTok + Reels)
and out_dir/feed.mp4 (1080x1350, Instagram and Facebook posts).
    python3 edit.py input.mp4 out_dir/ "name" "city" "institution"   (tags optional)

Colour: presets/color.txt. Audio is never changed.
Branding: the Hameem logo (branding/logo.png) on the whole video. 12 s after the recitation starts,
a gold-and-navy tag with the name and city slides in, then a second tag with the institution.
"""
import os, re, shutil, subprocess, sys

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


def duration(src):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 180.0


def anim(idx, t0, length, x, y, w, side, W):
    """Filter for a name tag: slides in from its side with a fade, stays, then fades out."""
    p = f"min(1,max(0,(t-{t0:.2f})/{SLIDE}))"
    off = f"(1-{p})*(1-{p})*(1-{p})"
    xe = f"{x}+{off}*({W}-{x})" if side == "right" else f"{x}-{off}*({x}+{w})"
    pre = (f"[{idx}:v]format=rgba,fade=t=in:st=0:d={SLIDE}:alpha=1,"
           f"fade=t=out:st={length - FADE_OUT:.2f}:d={FADE_OUT}:alpha=1,setpts=PTS-STARTPTS+{t0:.2f}/TB")
    return pre, f"overlay=x='{xe}':y={y}:eof_action=pass:eval=frame"


SLIDE, FADE_OUT = 0.7, 0.6
TAG_DELAY = 12.0     # seconds after the recitation starts
TAG1_LEN, GAP, TAG2_LEN = 7.0, 1.0, 7.0


def build(src, out_dir, info=None):
    """info: {"name", "city", "institution"} for the name tags (optional)."""
    info = info or {}
    os.makedirs(out_dir, exist_ok=True)
    work = os.path.join(out_dir, "_gfx")
    os.makedirs(work, exist_ok=True)
    color = preset("color.txt") or "null"
    dur = duration(src)
    t1 = speech_start(src) + TAG_DELAY
    if t1 + TAG1_LEN > dur:
        t1 = max(0.0, min(dur * 0.3, dur - TAG1_LEN - 1))
    t2 = t1 + TAG1_LEN + GAP
    names = list(FORMATS)
    inputs = ["-i", src]
    g = [f"[0:v]{color},fps=30,format=yuv420p,split={len(names)}" + "".join(f"[s{i}]" for i in range(len(names)))]

    def add_png(path, length=None):
        idx = len(inputs) // 2 if all(inputs[k] != "-loop" for k in range(0)) else None
        idx = sum(1 for a in inputs if a == "-i")
        inputs.extend(["-loop", "1", "-framerate", "30"] + (["-t", f"{length:.2f}"] if length else []) + ["-i", path])
        return idx

    for i, n in enumerate(names):
        W, H = FORMATS[n]
        g.append(f"[s{i}]split[b{i}][f{i}]")
        g.append(f"[b{i}]scale={W//4}:{H//4}:force_original_aspect_ratio=increase,crop={W//4}:{H//4},"
                 f"boxblur=10:2,eq=brightness=-0.08,scale={W}:{H}[bg{i}]")
        g.append(f"[f{i}]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg{i}]")
        g.append(f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,setsar=1[c{i}]")
        cur = f"c{i}"
        # Logo, whole video
        lx, ly = branding.logo(n, W, H, os.path.join(work, f"{n}-logo.png"))
        li = add_png(os.path.join(work, f"{n}-logo.png"), dur)
        g.append(f"[{li}:v]format=rgba,fade=t=in:st=0.3:d=0.8:alpha=1[lg{i}]")
        g.append(f"[{cur}][lg{i}]overlay={lx}:{ly}:shortest=1[l{i}]")
        cur = f"l{i}"
        tags = []
        if info.get("name"):
            tags.append((t1, TAG1_LEN, info["name"], info.get("city")))
        if info.get("institution"):
            tags.append((t2 if tags else t1, TAG2_LEN, info["institution"], None))
        for k, (t0, ln, a, b) in enumerate(tags):
            if t0 + 1 > dur:
                continue
            p = os.path.join(work, f"{n}-tag{k}.png")
            x, y, w, side = branding.tag(n, W, H, a, b, p)
            ti = add_png(p, ln)
            pre, ov = anim(ti, t0, ln, x, y, w, side, W)
            g.append(f"{pre}[tg{i}{k}]")
            g.append(f"[{cur}][tg{i}{k}]{ov}[t{i}{k}]")
            cur = f"t{i}{k}"
        g.append(f"[{cur}]null[v{i}]")
    audio_ok = has_audio(src)
    # Keep every copy under the website's 95 MB limit, whatever the length (smaller also helps the Drive copy).
    maxrate_k = int(min(4000, 85 * 8 * 1024 / max(dur, 1) - 200))
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(g)]
    for i, n in enumerate(names):
        cmd += ["-map", f"[v{i}]"]
        if audio_ok:
            # The voice is never changed: the original sound is copied as AAC (re-packed only so every app accepts it).
            cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", f"{maxrate_k}k",
                "-bufsize", f"{maxrate_k}k", "-profile:v", "high", "-movflags", "+faststart",
                "-t", f"{dur:.3f}", os.path.join(out_dir, n + ".mp4")]
    subprocess.run(cmd, check=True)
    shutil.rmtree(work, ignore_errors=True)
    return {n: os.path.join(out_dir, n + ".mp4") for n in names}


if __name__ == "__main__":
    info = dict(zip(["name", "city", "institution"], sys.argv[3:6]))
    for n, p in build(sys.argv[1], sys.argv[2], info).items():
        print(n, os.path.getsize(p) // 1024, "KB")
