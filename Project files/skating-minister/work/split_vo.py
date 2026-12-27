"""Split narration.md into voiceover text files and TTS copies.

voiceover/text/NN-slug.txt : clean narration (what the viewer hears, as written)
voiceover/tts/NN-slug.txt  : same text with pronunciation fixes for Speechelo (Nolan)
"""
import re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "narration.md"

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
DECADE = {"20": "twenties", "30": "thirties", "40": "forties", "50": "fifties", "60": "sixties",
          "70": "seventies", "80": "eighties", "90": "nineties"}


def two(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])


def year(m):
    y, s = m.group(1), m.group(2)
    hi, lo = int(y[:2]), int(y[2:])
    if s:                                   # 1790s -> seventeen nineties
        return f"{two(hi)} {DECADE[y[2:]]}"
    if 2000 <= int(y) < 2010:
        return "two thousand " + ONES[lo]
    if lo == 0:
        return f"{two(hi)} hundred"
    if lo < 10:
        return f"{two(hi)} oh {ONES[lo]}"
    return f"{two(hi)} {two(lo)}"


TTS_FIX = [
    ("Henri-Pierre Danloux", "Onree Pierre Danloo"), ("Danloux", "Danloo"),
    ("the Comte d'Artois", "the Count of Artwah"), ("Meslay", "Maylay"), ("Cramond", "Crammond"),
    ("Holyrood", "Hollyrood"), ("Macdonell", "Mac Donnell"), ("Viccy", "Vicky"), ("Lochend", "Loch End"),
]


def clean(block):
    out = []
    for ln in block.strip().split("\n"):
        s = ln.strip()
        if not s or s == "---" or s.startswith("`[") or s.startswith("#"):
            out.append("")
            continue
        out.append(s.replace("*", ""))
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


PARA_PAUSE = " [sPause sec=0.6 ePause]"   # Speechelo pause tag; US voices ignore blank lines


def tts(text):
    for a, b in TTS_FIX:
        text = text.replace(a, b)
    text = re.sub(r"\b(1[6-9]\d\d|20[0-2]\d)(s?)\b", year, text)
    paras = [p.replace("\n", " ") for p in text.strip().split("\n\n")]
    return (PARA_PAUSE + "\n\n").join(paras) + "\n"


def main():
    src = "\n" + SCRIPT.read_text(encoding="utf-8")
    parts = re.split(r"\n## (\d+)\. ([^\n]+)\n", src)
    chapters = [(int(parts[i]), parts[i + 1].strip(), parts[i + 2]) for i in range(1, len(parts), 3)]
    for d in ("text", "tts", "audio"):
        (ROOT / "voiceover" / d).mkdir(parents=True, exist_ok=True)
    for num, title, text in chapters:
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("'", "")).strip("-")
        name, text = f"{num:02d}-{slug}", clean(text)
        (ROOT / "voiceover" / "text" / f"{name}.txt").write_text(text, encoding="utf-8")
        t = tts(text)
        (ROOT / "voiceover" / "tts" / f"{name}.txt").write_text(t, encoding="utf-8")
        left = re.findall(r"\d{3,}|\*|[^\x00-\x7f]", t.replace("sec=0.6", ""))
        print(f"{name:34s} paras={text.count(chr(10)*2)+1:2d} words={len(text.split()):4d} tts_chars={len(t):5d} leftover={left}")


if __name__ == "__main__":
    main()
