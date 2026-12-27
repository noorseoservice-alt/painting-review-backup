"""Write the YouTube upload doc, with chapter times and end-screen time taken from the real timeline.
Usage: python upload_doc.py OUT.md [VIDEO.mp4]"""
import math, os, subprocess, sys

sys.argv, ARGS = sys.argv[:1] + ["640"], sys.argv[1:]
import chapters as C


def ts(x):
    x = int(math.floor(x)); return f"{x // 60}:{x % 60:02d}"


tl = C.timeline(); seg = {x["id"]: x for x in tl}; total = tl[-1]["start"] + tl[-1]["dur"]
if len(ARGS) > 1 and os.path.exists(ARGS[1]):
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ARGS[1]],
                                 capture_output=True, text=True).stdout.strip())
est = any(x.get("est") for x in tl)
chap = ["0:00 Almost everything in this painting is wrong"] + [f"{ts(seg[f'card{i}']['start'])} {C.TITLES[i]}" for i in range(1, 8)]
end0 = seg["end"]["start"]; el0 = max(math.ceil(end0), math.ceil(total - 20))

doc = f"""# YouTube upload: Washington Crossing the Delaware (Emanuel Leutze, 1851)

Video: "Washington Crossing the Delaware - Painting Review.mp4", {ts(total)}, 2560x1440.{"  **(times are estimates: voice not in yet)**" if est else ""}

## Title (pick one)
1. Everything Wrong With Washington Crossing the Delaware (And Why It Still Works)
2. Why Was America's Most Famous Painting Made in Germany? Washington Crossing the Delaware
3. Washington Crossing the Delaware: The Real Story vs The Painting

- **1:** the full search name sits in the middle, and "everything wrong" is a strong hook. This is my pick.
- **2:** the Germany twist is surprising, but the title is long and the search words come last, so phones may cut them off.
- **3:** clear and easy to find in search, but the least exciting of the three.

## Description (paste as-is)

On Christmas night, 1776, George Washington led a beaten army across the icy Delaware River in the dark. Seventy-five years later, a German-American painter turned that night into the most famous picture of the American Revolution. And almost everything in it is wrong.

We follow the desperate winter of 1776, the night crossing at McConkey's Ferry and the surprise attack on Trenton. Then we meet Emanuel Leutze, who painted it in Düsseldorf, Germany, and had to paint it twice. We look at what the painting gets wrong (the boat, the light, the flag, even Washington's face), who is in the boat, and why the picture still works. Should a history painting get the facts right, or the feeling? Tell us in the comments.

Chapters
{chr(10).join(chap)}

Sources
- The Metropolitan Museum of Art, New York: Washington Crossing the Delaware, 97.34
- Edward G. Lengel, General George Washington: A Military Life
- Thomas Paine, The American Crisis (1776)
- Natalie Spassky, American Paintings in the Metropolitan Museum of Art, vol. II (1985)
- Christie's, New York, sale of May 2022
- Journals of the Continental Congress, June 14, 1777
- Wikipedia: Washington Crossing the Delaware, Emanuel Leutze, Battle of Trenton (and the sources they cite)

Images
All paintings, prints and photographs shown are public domain or CC0, via Wikimedia Commons, The Metropolitan Museum of Art (Open Access), the National Gallery of Art, Washington, the Brooklyn Museum, Yale University Art Gallery, Independence National Historical Park, the New York Public Library, the White House collection and the US National Archives. The maps, the boat drawing, the night clock, the timelines and the army diagram are our own illustrations. The paintings by Larry Rivers (1953) and Robert Colescott (1975) are still in copyright, so they are not shown.

Music (YouTube Audio Library)
"Rapid Unscheduled Disassembly", "Frame-Dragging", "Level", "AETHER", "False Vacuum Decay", "EBB", "Laniakea" and "Red Shift" by Density & Time

Narration: AI voices, made with Google AI Studio.

Subscribe to Painting Review for the stories behind the world's most famous paintings.

#ArtHistory #WashingtonCrossingTheDelaware #AmericanRevolution

## Tags
Washington Crossing the Delaware, Emanuel Leutze, Leutze, George Washington, Battle of Trenton, Delaware River crossing, Christmas 1776, American Revolution, Revolutionary War, Metropolitan Museum of Art, famous paintings explained, art history, history painting, American history, Durham boat

## Pinned comment
Should a history painting get the facts right, or the feeling? What do you think Leutze got right?

## End screen
- The end-screen layout starts at {ts(end0)}, and the video ends at {ts(total)}.
- End-screen elements can last at most 20 seconds, so start them at **{ts(el0)}**.
- Place two video elements over the boxes ("Watch next" and "More stories") and a Subscribe element over the logo.

## Upload settings
- **Altered or synthetic content:** No.
  - These are real paintings, prints and photographs, with no AI images.
  - The illustrations are labelled on screen.
  - The two narration voices are AI-generated, and neither copies a real person.
- **Made for kids:** No.
- **Thumbnail:** you make it.
  - Ideas: Washington's face from the painting with a glowing ring, and a big white headline such as "IT'S ALL WRONG" or "PAINTED IN GERMANY?".
  - No blood or gruesome detail.
  - Keep the bottom-right corner empty, because YouTube's time badge sits there.

## When to publish
- **Publish date: not chosen yet.**
- The crossing happened on Christmas night, so searches for it rise through December.
- The Slave Ship goes public on 11 December. This video should be public a few days before Christmas so YouTube has time to show it; you pick the date.
- Post the Short only after this video is public.
"""
os.makedirs(os.path.dirname(os.path.abspath(ARGS[0])), exist_ok=True)
open(ARGS[0], "w", encoding="utf-8").write(doc); print("wrote", ARGS[0]); print("\n".join(chap)); print("end", ts(end0), "elements", ts(el0), "total", ts(total))
