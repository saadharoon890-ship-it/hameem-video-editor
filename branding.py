"""Hameem Quran Competition: logo, name bars, intro and outro, in the website's two themes.

Theme "dark": navy bar, gold edge, gold name.  Theme "light": ivory bar, gold edge, navy name.
Name: Aref Ruqaa (Riq'a).  City and institution: Jameel Noori Nastaleeq Kasheeda.
Every bar has the same size, place and look on every video; only the text changes, and it always fits inside.
"""
import math, os, re
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = {
    "ruqaa": os.path.join(HERE, "fonts", "ArefRuqaa-Bold.ttf"),
    "kasheeda": os.path.join(HERE, "fonts", "JameelNooriKasheeda.woff2"),
    "naskh_fallback": os.path.join(HERE, "fonts", "NotoNastaliqUrdu.ttf"),
    "latin": os.path.join(HERE, "fonts", "Cinzel.ttf"),
    "latin2": os.path.join(HERE, "fonts", "NotoSans.ttf"),
}
NAVY, NAVY2, DEEP = (10, 42, 69), (14, 58, 93), (6, 29, 49)
GOLD, GOLD2, GOLD_D = (214, 174, 98), (240, 215, 156), (156, 111, 34)
IVORY, IVORY2, CREAM = (255, 250, 240), (248, 238, 219), (241, 227, 198)
WHITE = (255, 255, 255)

THEMES = {
    "dark": dict(top=NAVY2, bottom=DEEP, edge=GOLD, edge2=GOLD2, name=GOLD2, sub=WHITE, pattern=GOLD,
                 pattern_a=26, card_top=NAVY2, card_bottom=DEEP, card_text=GOLD2, card_sub=WHITE, card_url=GOLD),
    "light": dict(top=IVORY, bottom=CREAM, edge=GOLD_D, edge2=GOLD, name=NAVY, sub=GOLD_D, pattern=GOLD_D,
                  pattern_a=30, card_top=IVORY, card_bottom=CREAM, card_text=NAVY, card_sub=GOLD_D, card_url=GOLD_D),
}
URDU_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")

# Fractions of the frame. Vertical stays clear of TikTok/Reels buttons and captions.
LAYOUT = {
    "youtube":  {"logo_h": 0.15, "logo_xy": (0.955, 0.06), "tag_w": 0.42, "tag_h": 0.15, "tag_y": 0.80},
    "vertical": {"logo_h": 0.085, "logo_xy": (0.93, 0.085), "tag_w": 0.80, "tag_h": 0.105, "tag_y": 0.62},
    "feed":     {"logo_h": 0.11, "logo_xy": (0.94, 0.05), "tag_w": 0.76, "tag_h": 0.13, "tag_y": 0.78},
}


def is_urdu(s):
    return bool(URDU_RE.search(s or ""))


def font(style, text, size):
    """style: 'name' (Riq'a) or 'sub' (Nastaliq Kasheeda). English text uses Cinzel / Noto Sans."""
    if is_urdu(text):
        path = F["ruqaa"] if style == "name" else F["kasheeda"]
        return ImageFont.truetype(path, size, layout_engine=ImageFont.Layout.RAQM), "rtl"
    f = ImageFont.truetype(F["latin" if style == "name" else "latin2"], size)
    try:
        f.set_variation_by_axes([700] if style == "name" else [100, 500])
    except Exception:
        pass
    return f, "ltr"


def fit(draw, style, text, max_w, max_h, size):
    while size > 8:
        f, d = font(style, text, size)
        b = draw.textbbox((0, 0), text, font=f, direction=d)
        if b[2] - b[0] <= max_w and b[3] - b[1] <= max_h:
            return f, d, b
        size -= 1
    return f, d, b


def star_pattern(w, h, cell, color, alpha):
    """Faint Islamic 8-point star (khatam) lattice."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = color + (alpha,)
    lw = max(1, cell // 28)
    for gy in range(-1, h // cell + 2):
        for gx in range(-1, w // cell + 2):
            cx, cy = gx * cell + (cell // 2 if gy % 2 else 0), gy * cell
            r = cell * 0.36
            pts = []
            for k in range(16):
                rr = r if k % 2 == 0 else r * 0.62
                a = math.pi / 8 * k
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.polygon(pts, outline=c, width=lw)
            d.ellipse((cx - r * 0.18, cy - r * 0.18, cx + r * 0.18, cy + r * 0.18), outline=c, width=lw)
    return img


def vgrad(w, h, top, bottom, a=255):
    g = Image.new("RGBA", (1, h))
    for y in range(h):
        t = y / max(1, h - 1)
        g.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (a,))
    return g.resize((w, h))


def rmask(w, h, r, inset=0):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((inset, inset, w - 1 - inset, h - 1 - inset), r, fill=255)
    return m


def corner_ornament(d, x, y, s, sx, sy, col):
    """Small gold diamond-and-curl in a corner. sx/sy = +1/-1 for direction."""
    d.polygon([(x, y + sy * s * 0.5), (x + sx * s * 0.5, y), (x + sx * s, y + sy * s * 0.5), (x + sx * s * 0.5, y + sy * s)], fill=col)
    d.line((x + sx * s * 1.15, y + sy * s * 0.5, x + sx * s * 2.6, y + sy * s * 0.5), fill=col, width=max(1, int(s * 0.14)))
    d.line((x + sx * s * 0.5, y + sy * s * 1.15, x + sx * s * 0.5, y + sy * s * 2.0), fill=col, width=max(1, int(s * 0.14)))


def logo(fmt, W, H, out):
    L = LAYOUT[fmt]
    src = Image.open(os.path.join(HERE, "branding", "logo.png")).convert("RGBA")
    h = int(H * L["logo_h"]); w = int(src.width * h / src.height)
    src = src.resize((w, h), Image.LANCZOS)
    pad = int(h * 0.18)
    canvas = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 190), (pad, pad), src.split()[3])
    canvas = Image.alpha_composite(canvas, sh.filter(ImageFilter.GaussianBlur(pad / 3)))
    canvas.alpha_composite(src, (pad, pad))
    canvas.save(out)
    return int(W * L["logo_xy"][0] - canvas.width + pad), int(H * L["logo_xy"][1] - pad)


def bar_body(w, h, T, shadow):
    """The embossed bar with gold edge, corner ornaments and faint Islamic pattern, with a soft drop shadow."""
    r = int(h * 0.22)
    img = Image.new("RGBA", (w + 2 * shadow, h + 2 * shadow), (0, 0, 0, 0))
    sd = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sd).rounded_rectangle((shadow, shadow + shadow // 3, shadow + w, shadow + h + shadow // 3), r, fill=(0, 0, 0, 160))
    img = Image.alpha_composite(img, sd.filter(ImageFilter.GaussianBlur(shadow / 2.2)))
    body = vgrad(w, h, T["top"], T["bottom"])
    body = Image.alpha_composite(body, star_pattern(w, h, int(h * 0.62), T["pattern"], T["pattern_a"]))
    hi = Image.new("RGBA", (w, h), (0, 0, 0, 0)); hd = ImageDraw.Draw(hi)
    for i in range(max(1, int(h * 0.14))):
        a = int(70 * (1 - i / (h * 0.14)))
        hd.line((0, i, w, i), fill=(255, 255, 255, a))
        hd.line((0, h - 1 - i, w, h - 1 - i), fill=(0, 0, 0, int(a * 1.2)))
    body = Image.alpha_composite(body, hi)
    img.paste(body, (shadow, shadow), rmask(w, h, r))
    d = ImageDraw.Draw(img)
    bw = max(2, int(h * 0.03))
    d.rounded_rectangle((shadow, shadow, shadow + w - 1, shadow + h - 1), r, outline=T["edge"] + (255,), width=bw)
    ins = int(h * 0.09)
    d.rounded_rectangle((shadow + ins, shadow + ins, shadow + w - 1 - ins, shadow + h - 1 - ins), max(1, r - ins),
                        outline=T["edge2"] + (140,), width=max(1, bw // 2))
    o = int(h * 0.08)
    for cx, cy, sx, sy in [(shadow + ins * 1.8, shadow + ins * 1.8, 1, 1), (shadow + w - ins * 1.8, shadow + ins * 1.8, -1, 1),
                           (shadow + ins * 1.8, shadow + h - ins * 1.8, 1, -1), (shadow + w - ins * 1.8, shadow + h - ins * 1.8, -1, -1)]:
        corner_ornament(d, cx, cy, o, sx, sy, T["edge"] + (255,))
    return img


def tag(rect, line1, line2, out, theme="dark", style1="name"):
    """Lower-third sized to the real picture (rect = x, y, w, h of the video inside the frame).
    One line: name (Riq'a), a small gold star, then city (Nastaliq), side by side; or one line of institution.
    Same height, style and place on every video; the width follows the text, and the text always fits.
    Returns (x, y, w, side)."""
    T = THEMES[theme]
    fx, fy, fw, fh = rect
    s = 3
    landscape = fw >= fh
    h = int(max(fh * (0.115 if landscape else 0.075), 64)) * s
    max_w = int(fw * (0.62 if landscape else 0.86)) * s
    min_w = int(fw * (0.16 if landscape else 0.30)) * s
    rtl = is_urdu(line1) or is_urdu(line2)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    pad = int(h * 0.50)
    name_h, sub_h = int(h * 0.66), int(h * 0.54)
    parts = [(line1, style1, T["name"], name_h if style1 == "name" else int(h * 0.60))]
    if line2:
        parts.append(("*", "sep", T["edge"], 0))
        parts.append((line2, "sub", T["sub"], sub_h))
    sep_w = int(h * 0.55)
    avail = max_w - 2 * pad - (sep_w if line2 else 0)
    # shrink together until the whole line fits
    scale = 1.0
    while True:
        fitted = []
        for text, st, col, sz in parts:
            if st == "sep":
                fitted.append((text, st, col, None, None, None)); continue
            f, dr = font(st, text, max(8, int(sz * scale)))
            bb = probe.textbbox((0, 0), text, font=f, direction=dr)
            fitted.append((text, st, col, f, dr, bb))
        tw = sum(bb[2] - bb[0] for *_, bb in fitted if bb)
        if tw <= avail or scale < 0.35:
            break
        scale -= 0.04
    content = tw + (sep_w if line2 else 0)
    w = max(min_w, min(max_w, content + 2 * pad))
    shadow = int(h * 0.18)
    img = bar_body(w, h, T, shadow)
    d = ImageDraw.Draw(img)
    cy = shadow + h // 2
    order = fitted if not rtl else fitted  # RTL: first part on the right
    x = shadow + w - pad if rtl else shadow + pad + (w - 2 * pad - content) // 2 * 0
    if rtl:
        x = shadow + w - pad - (w - 2 * pad - content) // 2
    else:
        x = shadow + pad + (w - 2 * pad - content) // 2
    shade = (0, 0, 0, 150) if theme == "dark" else (255, 255, 255, 210)
    off = max(1, h // 60)
    for text, st, col, f, dr, bb in order:
        if st == "sep":
            cx = x - sep_w // 2 if rtl else x + sep_w // 2
            rr = h * 0.075
            pts = [(cx + (rr if k % 2 == 0 else rr * 0.45) * math.cos(math.pi / 4 * k / 1), cy + (rr if k % 2 == 0 else rr * 0.45) * math.sin(math.pi / 4 * k / 1)) for k in range(8)]
            d.polygon(pts, fill=col + (255,))
            x = x - sep_w if rtl else x + sep_w
            continue
        tw_ = bb[2] - bb[0]
        tx = x - tw_ if rtl else x
        ty = cy - (bb[1] + bb[3]) // 2
        d.text((tx - bb[0] + off, ty + off), text, font=f, fill=shade, direction=dr)
        d.text((tx - bb[0], ty), text, font=f, fill=col + (255,), direction=dr)
        x = x - tw_ if rtl else x + tw_
    img = img.resize((img.width // s, img.height // s), Image.LANCZOS)
    img.save(out)
    shadow //= s
    margin = int(fw * 0.035)
    bottom = fy + fh * (0.92 if landscape else 0.90)
    x0 = fx + fw - margin - img.width + shadow if rtl else fx + margin - shadow
    return int(x0), int(bottom - img.height + shadow), img.width, ("right" if rtl else "left")


def logo_anim(rect, out_dir, fps=30, loop_s=6.0):
    """Corner logo with gentle life: it floats slowly, breathes a little, and a gold shine sweeps across it
    once every 6 seconds. Written as PNG frames (one loop). Returns (x, y, pattern)."""
    fx, fy, fw, fh = rect
    src = Image.open(os.path.join(HERE, "branding", "logo.png")).convert("RGBA")
    lh = int(max(fh * 0.17, 60)); lw = int(src.width * lh / src.height)
    base = src.resize((lw, lh), Image.LANCZOS)
    pad = int(lh * 0.25)
    Wc, Hc = lw + 2 * pad, lh + 2 * pad
    alpha = base.split()[3]
    os.makedirs(out_dir, exist_ok=True)
    n = int(fps * loop_s)
    for i in range(n):
        t = i / fps
        fr = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
        sc = 1 + 0.025 * math.sin(2 * math.pi * t / loop_s)
        dy = int(lh * 0.03 * math.sin(2 * math.pi * t / (loop_s / 2) + 1))
        im = base
        # shine: a soft light band moving across during the first 1.4 s of the loop
        if t < 1.4:
            band = Image.new("L", (lw, lh), 0); bd = ImageDraw.Draw(band)
            pos = -lw * 0.6 + (lw * 2.2) * (t / 1.4)
            bwid = lw * 0.35
            for k in range(int(bwid)):
                a = int(200 * math.sin(math.pi * k / bwid))
                x = pos + k
                bd.line((x, 0, x - lh * 0.5, lh), fill=a, width=2)
            band = Image.composite(band, Image.new("L", (lw, lh), 0), alpha)
            glow = Image.new("RGBA", (lw, lh), (255, 244, 214, 0)); glow.putalpha(band)
            im = Image.alpha_composite(base.copy(), glow)
        w2, h2 = int(lw * sc), int(lh * sc)
        im = im.resize((w2, h2), Image.LANCZOS)
        sh = Image.new("RGBA", (Wc, Hc), (0, 0, 0, 0))
        sm = im.split()[3]
        sh.paste((0, 0, 0, 170), ((Wc - w2) // 2, (Hc - h2) // 2 + dy + max(1, lh // 40)), sm)
        fr = Image.alpha_composite(fr, sh.filter(ImageFilter.GaussianBlur(max(1, lh // 30))))
        fr.alpha_composite(im, ((Wc - w2) // 2, (Hc - h2) // 2 + dy))
        fr.save(os.path.join(out_dir, f"l{i:03d}.png"))
    margin = int(fw * 0.03)
    return int(fx + fw - margin - Wc + pad), int(fy + margin - pad), os.path.join(out_dir, "l%03d.png")


INTRO = [("حٰمٓ اکیڈمی برائے مسابقاتِ اسلامیہ", "sub", "card_text", 0.075), ("مقابلۂ حفظِ قرآنِ کریم", "name", "card_sub", 0.06)]
OUTRO = [("FOLLOW FOR MORE", "name", "card_text", 0.06), ("www.hameemquran.com", "url", "card_url", 0.032)]


TYPE_START, TYPE_STEP = 0.9, 0.075   # outro: first letter at 0.9 s, then one letter every 75 ms


def type_times(rows):
    """Times (s) at which each typed letter appears, for the typing sound."""
    text = rows[0][0]
    return [TYPE_START + i * TYPE_STEP for i, ch in enumerate(text) if ch != " "]


def card_frames(W, H, rows, theme, seconds, fps=30, typing=False):
    """Yields RGB frames for an intro/outro: themed background with pattern, logo grows in with glow, text fades up.
    typing=True: the first line is typed letter by letter with a blinking cursor (outro)."""
    T = THEMES[theme]
    bg = vgrad(W, H, T["card_top"], T["card_bottom"])
    bg = Image.alpha_composite(bg, star_pattern(W, H, int(min(W, H) * 0.16), T["pattern"], T["pattern_a"] // 2 + 6))
    d = ImageDraw.Draw(bg)
    m = int(min(W, H) * 0.04)
    d.rectangle((m, m, W - m, H - m), outline=T["edge"] + (255,), width=max(2, m // 12))
    d.rectangle((m * 1.4, m * 1.4, W - m * 1.4, H - m * 1.4), outline=T["edge"] + (120,), width=1)
    for cx, cy, sx, sy in [(m * 1.8, m * 1.8, 1, 1), (W - m * 1.8, m * 1.8, -1, 1), (m * 1.8, H - m * 1.8, 1, -1), (W - m * 1.8, H - m * 1.8, -1, -1)]:
        corner_ornament(d, cx, cy, m * 0.5, sx, sy, T["edge"] + (255,))
    lg0 = Image.open(os.path.join(HERE, "branding", "logo.png")).convert("RGBA")
    if theme == "light":  # deeper gold logo on ivory
        tint = Image.new("RGBA", lg0.size, GOLD_D + (255,)); tint.putalpha(lg0.split()[3]); lg0 = tint
    lh = int(H * (0.26 if H > W else 0.34))
    lg0 = lg0.resize((int(lg0.width * lh / lg0.height), lh), Image.LANCZOS)
    ly = int(H * (0.16 if H > W else 0.08))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); glow.paste(T["edge"] + (140,), ((W - lg0.width) // 2, ly), lg0.split()[3])
    glow = glow.filter(ImageFilter.GaussianBlur(lh // 8))
    # text layer(s)
    def text_layer(rows_, upto=None, skip_first=False):
        tl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
        y = ly + lh + int(H * 0.05)
        cursor = None
        for ri, (text, st, colkey, frac) in enumerate(rows_):
            f, dr, b = fit(td, "sub" if st == "url" else st, text, int(W * 0.84), int(H * frac * 1.6), int(H * frac))
            if st == "url":
                f = ImageFont.truetype(F["latin2"], int(H * frac)); dr = "ltr"; b = td.textbbox((0, 0), text, font=f)
            x0 = (W - (b[2] - b[0])) // 2 - b[0]
            shown = text if (upto is None or ri > 0) else text[:upto]
            if shown and not (skip_first and ri == 0):
                td.text((x0, y - b[1]), shown, font=f, fill=T[colkey] + (255,), direction=dr)
            if ri == 0 and upto is not None:
                cx = x0 + (td.textlength(shown, font=f) if shown else 0) + int(H * 0.004)
                cursor = (cx, y, cx + max(3, int(H * 0.004)), y + (b[3] - b[1]))
            y += b[3] - b[1] + int(H * 0.03)
        return tl, cursor

    if typing:
        first = [rows[0]]
        layers = [text_layer(first, k) for k in range(len(rows[0][0]) + 1)]
        # url layer = full minus first line: draw rows with first line blanked
        url_layer, _ = text_layer(rows, skip_first=True)
    else:
        tl, _ = text_layer(rows)
    n = int(seconds * fps)
    ease = lambda t: 1 - (1 - t) ** 3
    for i in range(n):
        t = i / fps
        a = ease(min(1, t / 1.0))                  # logo in over 1 s
        tt = ease(min(1, max(0, (t - 0.5) / 0.8)))  # text in from 0.5 s
        out_f = min(1, max(0, (seconds - t) / 0.4)) # fade to black in the last 0.4 s
        fr = bg.copy()
        g = glow.copy(); g.putalpha(g.split()[3].point(lambda v: int(v * a))); fr.alpha_composite(g)
        sc = 0.85 + 0.15 * a
        lg = lg0.resize((max(1, int(lg0.width * sc)), max(1, int(lg0.height * sc))), Image.LANCZOS)
        lg.putalpha(lg.split()[3].point(lambda v: int(v * a)))
        fr.alpha_composite(lg, ((W - lg.width) // 2, ly + (lg0.height - lg.height) // 2))
        if typing:
            k = 0 if t < TYPE_START else min(len(rows[0][0]), int((t - TYPE_START) / TYPE_STEP) + 1)
            lay, cur = layers[k]
            fr.alpha_composite(lay)
            done_t = TYPE_START + len(rows[0][0]) * TYPE_STEP
            if cur and (t < done_t or int(t * 2.5) % 2 == 0) and t >= TYPE_START - 0.3:
                ImageDraw.Draw(fr).rectangle(cur, fill=T["card_text"] + (255,))
            ua = ease(min(1, max(0, (t - done_t - 0.1) / 0.5)))
            if ua > 0:
                u = url_layer.copy(); u.putalpha(u.split()[3].point(lambda v: int(v * ua))); fr.alpha_composite(u)
        else:
            t2 = tl.copy(); t2.putalpha(t2.split()[3].point(lambda v: int(v * tt)))
            fr.alpha_composite(t2, (0, int((1 - tt) * H * 0.02)))
        fr = fr.convert("RGB")
        if out_f < 1:
            fr = Image.blend(Image.new("RGB", (W, H)), fr, out_f)
        yield fr
