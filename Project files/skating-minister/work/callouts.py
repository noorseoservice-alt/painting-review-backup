"""Callouts: circle the thing being talked about, zoom to it, and write a short note beside it.

This replaces the old name-with-an-orange-line captions, which the user does not want.
Every position is a fraction of the painting (0-1), so it works at any image size.

A callout is a dict:
  obj   (cx, cy, rx, ry)   the ellipse to circle
  a, b  (cx, cy, width)    camera at the start and after the zoom
  title, note              short: 2-5 words, then one line of detail
  side  "left" | "right"   where the note goes (pick the emptier side)
  mode  "ring"  = camera zooms in on the object
        "inset" = camera stays wide and a round magnified view opens beside it
"""
import math
from functools import lru_cache
from PIL import Image, ImageChops, ImageDraw, ImageFilter

RING = (255, 244, 224)
DIM = 0.40          # how dark the rest of the picture gets
ZOOM_T = 1.9        # seconds for the camera move


def _wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


def _note_size(B, title, note, maxw):
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    f1, f2 = B.font("serif_semi", 60), B.font("sans", 38)
    l1, l2 = _wrap(d, title, f1, maxw), _wrap(d, note, f2, maxw)
    h = len(l1) * B.s(68) + (B.s(10) + len(l2) * B.s(50) if l2 else 0)
    w = max([d.textlength(x, font=f1) for x in l1] + [d.textlength(x, font=f2) for x in l2])
    return f1, f2, l1, l2, int(w), h


def draw_note(B, lay, x, y, title, note, maxw, a):
    """Name on top, one short detail under it. No line, no box."""
    f1, f2, l1, l2, w, h = _note_size(B, title, note, maxw)
    d = ImageDraw.Draw(lay)
    for ln in l1:
        d.text((x + B.s(2), y + B.s(2)), ln, font=f1, fill=(0, 0, 0, int(190 * a)))
        d.text((x, y), ln, font=f1, fill=B.CREAM + (int(255 * a),)); y += B.s(68)
    y += B.s(10)
    for ln in l2:
        d.text((x + B.s(2), y + B.s(2)), ln, font=f2, fill=(0, 0, 0, int(190 * a)))
        d.text((x, y), ln, font=f2, fill=B.CREAM + (int(232 * a),)); y += B.s(50)


@lru_cache(maxsize=4)
def side_shade(W, H, side):
    """Soft shadow on one side, so the note reads on any picture."""
    n = int(W * 0.46); g = Image.new("L", (n, 1))
    for i in range(n):
        g.putpixel((i, 0), int(185 * (i / (n - 1)) ** 1.3))
    if side == "left":
        g = g.transpose(Image.FLIP_LEFT_RIGHT)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    black = Image.new("RGBA", (n, H), (0, 0, 0, 255)); black.putalpha(g.resize((n, H)))
    lay.paste(black, (W - n if side == "right" else 0, 0)); return lay


def side_note_layer(B, title, note, side="right"):
    """Note beside a portrait, print or document (used for footage without a circle)."""
    lay = side_shade(B.W, B.H, side).copy(); maxw = B.s(500)
    _, _, _, _, w, h = _note_size(B, title, note, maxw)
    x = B.W - B.s(96) - w if side == "right" else B.s(96)
    draw_note(B, lay, x, (B.H - h) // 2, title, note, maxw, 1.0); return lay


def _camera(B, img, v):
    vw = v[2] * img.width; vh = vw * B.H / B.W
    if vh > img.height:
        vh = img.height; vw = vh * B.W / B.H
    x0 = min(max(v[0] * img.width - vw / 2, 0), img.width - vw)
    y0 = min(max(v[1] * img.height - vh / 2, 0), img.height - vh)
    return x0, y0, vw


def _ring(B, size, box, sweep, width, a):
    """Anti-aliased ring that draws itself on, with a dark edge so it shows on pale skin too."""
    ss = 2; lay = Image.new("RGBA", (size[0] * ss, size[1] * ss), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    bx = [v * ss for v in box]
    for extra, col in ((B.s(5), (0, 0, 0, int(150 * a))), (0, RING + (int(255 * a),))):
        e = extra * ss // 2
        d.arc((bx[0] - e, bx[1] - e, bx[2] + e, bx[3] + e), -120, -120 + sweep, fill=col, width=width * ss + e * 2)
    return lay.resize(size, Image.LANCZOS)


def callout_frame(B, img, c, lt, dur):
    W, H = B.W, B.H; mode = c.get("mode", "ring"); side = c.get("side", "right")
    it = lt / max(0.4, min(1.0, (dur - 0.45) / 4.0))          # short shots run the whole move faster, so the note can be read
    e = B.ease(it / ZOOM_T); drift = max(0.0, lt - ZOOM_T * 0.6) / max(dur, 1.0)
    va, vb = c["a"], c["b"]
    v = [va[i] + (vb[i] - va[i]) * e for i in range(3)]; v[2] *= 1.0 - 0.035 * drift
    x0, y0, vw = _camera(B, img, v); k = W / vw
    fr = B.view(img, x0, y0, vw)
    ox, oy = (c["obj"][0] * img.width - x0) * k, (c["obj"][1] * img.height - y0) * k
    rx, ry = c["obj"][2] * img.width * k, c["obj"][3] * img.height * k
    out_a = B.ease((dur - lt) / 0.45)
    a_dim = B.ease((it - 0.9) / 0.7) * out_a
    a_ring = out_a if it > 1.0 else 0.0
    sweep = 360 * B.ease((it - 1.0) / 0.9)
    a_txt = B.ease((it - 1.7) / 0.6) * out_a
    if a_dim > 0:                                       # darken everything outside the circle
        q = 8; m = Image.new("L", (W // q, H // q), int(255 * DIM * a_dim))
        ImageDraw.Draw(m).ellipse(((ox - rx) / q, (oy - ry) / q, (ox + rx) / q, (oy + ry) / q), fill=0)
        m = m.filter(ImageFilter.GaussianBlur(B.s(10) / q)).resize((W, H), Image.BILINEAR)
        fr = Image.composite(Image.new("RGB", (W, H)), fr, m)
    fr = fr.convert("RGBA")
    if a_txt > 0:
        fr.alpha_composite(B.with_alpha(side_shade(W, H, side), a_txt * 0.75))
    if sweep > 1 and a_ring > 0:
        pad = B.s(14); bx = [int(ox - rx) - pad, int(oy - ry) - pad, int(ox + rx) + pad, int(oy + ry) + pad]
        cx0, cy0, cx1, cy1 = max(bx[0], 0), max(bx[1], 0), min(bx[2], W), min(bx[3], H)
        if cx1 > cx0 and cy1 > cy0:
            r = _ring(B, (bx[2] - bx[0], bx[3] - bx[1]), (pad, pad, bx[2] - bx[0] - pad, bx[3] - bx[1] - pad), sweep, B.s(5), a_ring)
            fr.alpha_composite(r.crop((cx0 - bx[0], cy0 - bx[1], cx1 - bx[0], cy1 - bx[1])), (cx0, cy0))
    maxw = B.s(500); _, _, _, _, tw, th = _note_size(B, c["title"], c["note"], maxw)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if mode == "inset":                                 # round magnified view beside the picture
        R = B.s(250); ix = W - B.s(110) - R if side == "right" else B.s(110) + R
        top = (H - (2 * R + B.s(34) + th)) // 2; iy = top + R
        g = B.ease((it - 1.5) / 0.7) * out_a
        if g > 0:
            sc = int(R * (0.7 + 0.3 * g)); src_r = max(c["obj"][2] * img.width, c["obj"][3] * img.height) * 1.12
            ccx, ccy = c["obj"][0] * img.width, c["obj"][1] * img.height
            lens = img.transform((2 * sc, 2 * sc), Image.AFFINE, (src_r / sc, 0, ccx - src_r, 0, src_r / sc, ccy - src_r), resample=Image.BICUBIC).convert("RGBA")
            mk = Image.new("L", (4 * sc, 4 * sc), 0); ImageDraw.Draw(mk).ellipse((2, 2, 4 * sc - 3, 4 * sc - 3), fill=255)
            lens.putalpha(mk.resize((2 * sc, 2 * sc), Image.LANCZOS).point(lambda p: int(p * g)))
            lay.alpha_composite(lens, (ix - sc, iy - sc)); pad = B.s(10); n = 2 * sc + 2 * pad
            lay.alpha_composite(_ring(B, (n, n), (pad, pad, n - pad, n - pad), 360, B.s(4), g), (ix - sc - pad, iy - sc - pad))
            _lead(B, lay, ox, oy, rx, ry, ix, iy, sc, g * 0.9)
        draw_note(B, lay, int(ix - tw / 2), top + 2 * R + B.s(34), c["title"], c["note"], maxw, a_txt)
    else:
        x = W - B.s(96) - tw if side == "right" else B.s(96)
        y = int(min(max(oy - th / 2, B.s(90)), H - B.s(90) - th))
        tx = x - B.s(26) if side == "right" else x + tw + B.s(26)
        edge = ox + rx + B.s(6) if side == "right" else ox - rx - B.s(6)
        if (side == "right" and tx - edge > B.s(30)) or (side == "left" and edge - tx > B.s(30)):
            g = B.ease((it - 1.5) / 0.5); d = ImageDraw.Draw(lay)
            d.line((edge, oy, edge + (tx - edge) * g, oy), fill=RING + (int(210 * out_a * (1 if g > 0 else 0)),), width=B.s(2))
        draw_note(B, lay, int(x), y, c["title"], c["note"], maxw, a_txt)
    fr.alpha_composite(lay); return fr.convert("RGB")


def _lead(B, lay, ox, oy, rx, ry, ix, iy, R, a):
    """Thin pointer from the small circle to the magnified one."""
    ang = math.atan2(iy - oy, ix - ox); t = 1 / math.sqrt((math.cos(ang) / rx) ** 2 + (math.sin(ang) / ry) ** 2)
    p = (ox + math.cos(ang) * (t + B.s(5)), oy + math.sin(ang) * (t + B.s(5)), ix - math.cos(ang) * (R + B.s(3)), iy - math.sin(ang) * (R + B.s(3)))
    ImageDraw.Draw(lay).line(p, fill=RING + (int(210 * a),), width=B.s(2))
