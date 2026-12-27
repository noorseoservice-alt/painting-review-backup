"""narration.txt for the dialogue version: same paragraph ids as before, text from the dialogue script (years and numbers as digits)."""
import os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); script = open(os.path.expanduser("~/Downloads/Painting Review/Washington dialogue script.md"), encoding="utf-8").read()
NUMS = [("seventeen seventy-six","1776"),("seventeen seventy-seven","1777"),("December nineteenth","December 19"),("December twenty-fifth","December 25"),("twenty-four hundred","2,400"),
        ("September fifth, nineteen forty-two","September 5, 1942"),("eighteen sixteen","1816"),("eighteen forty-eight","1848"),("eighteen forty","1840"),("eighteen fifty-one","1851"),("eighteen fifty-three","1853"),
        ("eighteen fifty","1850"),("eighteen ninety-seven","1897"),("nineteen seventy-nine","1979"),("twenty fourteen","2014"),("twenty twenty-two","2022"),("two thousand seven","2007"),("eighteen sixty-four","1864"),
        ("nineteen fifty-three","1953"),("nineteen seventy-five","1975"),("nineteen ninety-nine","1999"),("June fourteenth","June 14"),("more than a hundred and seventy","more than 170"),("next hundred and seventy","next 170")]
STARTS = {0:["A small boat","Washington Crossing the Delaware. I think","Not quite.","Then how did"],
 1:["December, 1776","And the army itself","On December 19","Across the river","So Washington decides","But the crossing nearly"],
 2:["On the afternoon","And then the weather","Who was rowing?","Did they make it","And Washington had planned","They march through","What happens then?","I always heard","It sounds like"],
 3:["Okay, who was","By 1840","Many young American","Then came 1848","And how did that go?","So this American scene","In 1850 the painting"],
 4:["Just after","Is it still there?","Destroyed? Then","In October, 1851","Stand in front","A third one?","So the image survived"],
 5:["Start with the light","Next, the flag","Then the boat","But a small boat","His face looks older","So is the painting"],
 6:["Look at the men","Near the front","I've read that","Can we name","That was the message"],
 7:["For a time","Meanwhile","Every copy","A photograph of the real","He painted it for Europe","If you enjoy"]}
out = []
for i, sec in enumerate(re.split(r"^## ", script, flags=re.M)[1:]):
    text = " ".join(l[3:].strip() for l in sec.splitlines() if re.match(r"[MW]: ", l))
    for a, b in NUMS: text = text.replace(a, b)
    pos = [text.index(x) for x in STARTS[i]] + [len(text)]
    assert pos == sorted(pos), (i, pos)
    out.append(f"## {i}. {sec.splitlines()[0].upper()}")
    for k in range(len(pos) - 1): out.append(f"S{i}.{k + 1}|{text[pos[k]:pos[k + 1]].strip()}")
open(os.path.join(R, "narration.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
