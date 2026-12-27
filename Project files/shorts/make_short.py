"""Make a vertical YouTube Short from a finished long video.

Layout (1080x1920): blurred, darkened copy of the video fills the frame; the 16:9 video sits
in the middle at full width; a headline sits above it; a "full story" line appears at the end.

usage: python make_short.py SOURCE.mp4 START END "HEADLINE" "CTA" OUT.mp4 [OUT_HEIGHT]
       Use "|" in HEADLINE for your own line breaks. OUT_HEIGHT 640 gives a 360x640 sample; leave it out for 1080x1920.
"""
import os, subprocess, sys, tempfile, textwrap
import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

FF = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1080, 1920
VID_H = W * 9 // 16                      # 607
VID_Y = (H - VID_H) // 2 - 40            # video a little above centre
BASK = "/System/Library/Fonts/Supplemental/Baskerville.ttc"
AVEN = "/System/Library/Fonts/Avenir Next.ttc"
ORANGE = (232, 146, 60)


def font(path, idx, size):
    return ImageFont.truetype(path, size, index=idx)


def centered(d, y, lines, f, fill, gap=12, shadow=True):
    for ln in lines:
        w = d.textlength(ln, font=f)
        x = (W - w) / 2
        if shadow:
            d.text((x + 3, y + 3), ln, font=f, fill=(0, 0, 0, 170))
        d.text((x, y), ln, font=f, fill=fill)
        y += f.size + gap
    return y


def overlays(headline, cta, tmp):
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(top)
    fs = font(AVEN, 7, 34)
    centered(d, 150, ["PAINTING REVIEW"], fs, ORANGE, shadow=False)
    fh = font(BASK, 4, 74)
    lines = headline.split("|") if "|" in headline else textwrap.wrap(headline, 20)
    y0 = VID_Y - 60 - len(lines) * (fh.size + 14)
    centered(d, y0, lines, fh, (255, 255, 255, 255), gap=14)
    a = os.path.join(tmp, "top.png"); top.save(a)

    end = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(end)
    fc = font(AVEN, 2, 52)
    lines = textwrap.wrap(cta, 26)
    y = VID_Y + VID_H + 90
    pad = 34
    bh = len(lines) * (fc.size + 12) + pad * 2
    d.rounded_rectangle((90, y - pad, W - 90, y - pad + bh), 40, fill=(0, 0, 0, 150), outline=ORANGE + (255,), width=4)
    centered(d, y, lines, fc, (255, 255, 255, 255), shadow=False)
    b = os.path.join(tmp, "end.png"); end.save(b)
    return a, b


def main():
    src, t0, t1, headline, cta, out = sys.argv[1:7]
    oh = int(sys.argv[7]) if len(sys.argv) > 7 else H
    t0, t1 = float(t0), float(t1)
    dur = t1 - t0
    cta_at = max(0.0, dur - 6.0)
    with tempfile.TemporaryDirectory() as tmp:
        top, end = overlays(headline, cta, tmp)
        fc = (
            f"[0:v]fps=30,split[a][b];"
            f"[a]scale=-2:{H},crop={W}:{H},scale={W // 4}:{H // 4},boxblur=12:2,scale={W}:{H},eq=brightness=-0.22:saturation=0.8[bg];"
            f"[b]scale={W}:{VID_H}[fg];"
            f"[bg][fg]overlay=0:{VID_Y}[v1];[v1][1:v]overlay=0:0[v2];"
            f"[v2][2:v]overlay=0:0:enable='gte(t,{cta_at:.2f})'[v3];"
            f"[v3]fade=in:st=0:d=0.25,fade=out:st={dur - 0.5:.2f}:d=0.5,scale=-2:{oh},format=yuv420p[v];"
            f"[0:a]afade=out:st={dur - 0.7:.2f}:d=0.7[aud]"
        )
        crf = "17" if oh >= H else "26"
        cmd = [FF, "-y", "-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src, "-loop", "1", "-i", top, "-loop", "1", "-i", end,
               "-filter_complex", fc, "-map", "[v]", "-map", "[aud]", "-t", f"{dur:.3f}",
               "-c:v", "libx264", "-preset", "slow", "-crf", crf, "-colorspace", "bt709", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out]
        r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if r.returncode:
            sys.exit(r.stderr[-1500:])
    print("wrote", out)


if __name__ == "__main__":
    main()
