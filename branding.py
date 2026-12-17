"""Hameem Quran Competition: draw the logo and the name tags (gold and navy theme) as transparent PNGs."""
import os, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONT = {k: os.path.join(HERE, "fonts", v) for k, v in
        {"urdu": "NotoNastaliqUrdu.ttf", "latin": "Cinzel.ttf", "latin2": "NotoSans.ttf"}.items()}
NAVY, DEEP, GOLD, GOLD2, WHITE = (10, 42, 69), (6, 29, 49), (214, 174, 98), (240, 215, 156), (255, 255, 255)
URDU_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")

# Where things go for each format (fractions of the frame). Vertical keeps clear of TikTok/Reels buttons and captions.
LAYOUT = {
    "youtube":  {"logo_h": 0.15, "logo_xy": (0.955, 0.06), "tag_w": 0.50, "tag_h": 0.135, "tag_y": 0.80},
    "vertical": {"logo_h": 0.085, "logo_xy": (0.93, 0.085), "tag_w": 0.84, "tag_h": 0.095, "tag_y": 0.62},
    "feed":     {"logo_h": 0.11, "logo_xy": (0.94, 0.05), "tag_w": 0.80, "tag_h": 0.12, "tag_y": 0.78},
}


def is_urdu(s):
    return bool(URDU_RE.search(s or ""))


def font_for(text, size, bold=True):
    if is_urdu(text):
        f = ImageFont.truetype(FONT["urdu"], size, layout_engine=ImageFont.Layout.RAQM)
        try: f.set_variation_by_axes([700 if bold else 400])
        except Exception: pass
        return f, "rtl"
    f = ImageFont.truetype(FONT["latin" if bold else "latin2"], size)
    try: f.set_variation_by_axes([700] if bold else [100, 600])
    except Exception: pass
    return f, "ltr"


def fit(draw, text, max_w, size, bold=True):
    while size > 10:
        f, d = font_for(text, size, bold)
        box = draw.textbbox((0, 0), text, font=f, direction=d)
        if box[2] - box[0] <= max_w:
            return f, d, box
        size -= 2
    return f, d, box


def logo(fmt, W, H, out):
    L = LAYOUT[fmt]
    src = Image.open(os.path.join(HERE, "branding", "logo.png")).convert("RGBA")
    h = int(H * L["logo_h"]); w = int(src.width * h / src.height)
    src = src.resize((w, h), Image.LANCZOS)
    pad = int(h * 0.18)
    canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 190), (pad, pad), src.split()[3])
    canvas = Image.alpha_composite(canvas, shadow.filter(ImageFilter.GaussianBlur(pad / 3)))
    canvas.alpha_composite(src, (pad, pad))
    canvas.save(out)
    x = int(W * L["logo_xy"][0] - canvas.width + pad); y = int(H * L["logo_xy"][1] - pad)
    return x, y


def tag(fmt, W, H, line1, line2, out):
    """A navy bar with a gold edge. line1 big (gold), line2 smaller (white). Returns (x, y, w, side)."""
    L = LAYOUT[fmt]
    w, h = int(W * L["tag_w"]), int(H * L["tag_h"])
    rtl = is_urdu(line1) or is_urdu(line2)
    s = 2  # draw at 2x, then shrink, for smooth edges
    img = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = int(h * s * 0.16)
    accent = int(h * s * 0.09)
    d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r, fill=DEEP + (235,))
    # soft navy gradient
    grad = Image.new("RGBA", img.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(grad)
    for i in range(h * s):
        a = int(120 * (1 - i / (h * s)))
        gd.line((0, i, w * s, i), fill=NAVY + (a,))
    mask = Image.new("L", img.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * s - 1, h * s - 1), r, fill=255)
    img = Image.composite(Image.alpha_composite(img, grad), img, mask); d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, w * s - 1, h * s - 1), r, outline=GOLD + (255,), width=max(2, s * 2))
    ax = w * s - accent - int(r * 0.6) if rtl else int(r * 0.6)
    d.rounded_rectangle((ax, int(h * s * 0.18), ax + accent, int(h * s * 0.82)), accent // 2, fill=GOLD + (255,))
    pad = int(r * 0.6) + accent + int(h * s * 0.16)
    max_w = w * s - pad - int(h * s * 0.2)
    gap = int(h * s * 0.04)
    lines = [(line1, GOLD2, 0.42, True), (line2, WHITE, 0.30, False)] if line2 else [(line1, GOLD2, 0.50, True)]
    scale = 1.0
    while True:  # shrink until both lines fit the bar height (Nastaliq is tall)
        fitted = []
        for text, col, frac, bold in lines:
            f, dr, box = fit(d, text, max_w, int(h * s * frac * scale), bold)
            fitted.append((text, col, f, dr, box))
        total = sum(b[3] - b[1] for *_, b in fitted) + gap * (len(fitted) - 1)
        if total <= h * s * 0.80 or scale < 0.4:
            break
        scale -= 0.05
    content_w = max(b[2] - b[0] for *_, b in fitted)
    # Shrink the bar to the text, but keep it at least 55% of its full width.
    new_w = max(int(w * s * 0.55), content_w + pad + int(h * s * 0.3))
    if new_w < w * s:
        cut = w * s - new_w
        img = img.crop((cut, 0, w * s, h * s)) if rtl else img.crop((0, 0, new_w, h * s))
        # redraw the rounded edge on the cut side
        base = Image.new("RGBA", img.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(base)
        bd.rounded_rectangle((0, 0, img.width - 1, h * s - 1), r, fill=(255, 255, 255, 255))
        m = base.split()[3]
        img.putalpha(Image.composite(img.split()[3], Image.new("L", img.size, 0), m))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, img.width - 1, h * s - 1), r, outline=GOLD + (255,), width=max(2, s * 2))
        w = img.width // s
    W_s = img.width
    y = (h * s - total) // 2
    for text, col, f, dr, box in fitted:
        tw = box[2] - box[0]
        x = (W_s - pad - tw) if rtl else pad
        d.text((x - box[0], y - box[1]), text, font=f, fill=col + (255,), direction=dr)
        y += box[3] - box[1] + gap
    img = img.resize((w, h), Image.LANCZOS)
    img.save(out)
    margin = int(W * 0.045)
    x = W - w - margin if rtl else margin
    return x, int(H * L["tag_y"] - h / 2), w, ("right" if rtl else "left")
