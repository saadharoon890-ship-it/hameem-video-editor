#!/usr/bin/env python3
"""Hameem Quran Competition: make 3 platform copies of one recitation video.

    python3 edit.py input.mp4 out_dir/

Writes out_dir/youtube.mp4 (1920x1080), out_dir/vertical.mp4 (1080x1920, TikTok + Reels)
and out_dir/feed.mp4 (1080x1350, Instagram and Facebook posts).
Colour: presets/color.txt. Audio: presets/audio.txt (empty = audio left as it is).
Branding: put branding/youtube.png, branding/vertical.png, branding/feed.png (transparent PNG,
same size as the video) and it is laid over the video. No file = no overlay.
"""
import os, subprocess, sys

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


def build(src, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    color = preset("color.txt") or "null"
    audio = preset("audio.txt")
    names = list(FORMATS)
    inputs = ["-i", src]
    overlays = {}
    for n in names:
        png = os.path.join(HERE, "branding", n + ".png")
        if os.path.exists(png):
            overlays[n] = len(inputs) // 2
            inputs += ["-i", png]
    g = [f"[0:v]{color},fps=30,format=yuv420p,split={len(names)}" + "".join(f"[s{i}]" for i in range(len(names)))]
    for i, n in enumerate(names):
        w, h = FORMATS[n]
        # Fill the frame with a soft blurred copy, then fit the whole recitation on top (nothing is cut off).
        g.append(f"[s{i}]split[b{i}][f{i}]")
        g.append(f"[b{i}]scale={w//4}:{h//4}:force_original_aspect_ratio=increase,crop={w//4}:{h//4},"
                 f"boxblur=10:2,eq=brightness=-0.08,scale={w}:{h}[bg{i}]")
        g.append(f"[f{i}]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[fg{i}]")
        last = f"[v{i}]" if n not in overlays else f"[p{i}]"
        g.append(f"[bg{i}][fg{i}]overlay=(W-w)/2:(H-h)/2,setsar=1{last}")
        if n in overlays:
            g.append(f"[p{i}][{overlays[n]}:v]overlay=0:0[v{i}]")
    audio_ok = has_audio(src)
    # Keep every copy under the website's 95 MB limit, whatever the length (smaller also helps the Drive copy).
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                               capture_output=True, text=True).stdout.strip() or 180)
    maxrate_k = int(min(4000, 85 * 8 * 1024 / max(dur, 1) - 200))
    if audio_ok:
        g.append(f"[0:a]{audio or 'anull'},asplit={len(names)}" + "".join(f"[a{i}]" for i in range(len(names))))
    cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(g)]
    for i, n in enumerate(names):
        cmd += ["-map", f"[v{i}]"]
        if audio_ok:
            cmd += ["-map", f"[a{i}]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", f"{maxrate_k}k",
                "-bufsize", f"{maxrate_k}k",
                "-profile:v", "high", "-movflags", "+faststart", os.path.join(out_dir, n + ".mp4")]
    subprocess.run(cmd, check=True)
    return {n: os.path.join(out_dir, n + ".mp4") for n in names}


if __name__ == "__main__":
    for n, p in build(sys.argv[1], sys.argv[2]).items():
        print(n, os.path.getsize(p) // 1024, "KB")
