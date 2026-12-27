"""Write the YouTube upload doc for Lady Jane Grey, with chapter times and end-screen time taken from the real timeline.
Usage: python upload_doc_jane.py OUT.md [VIDEO.mp4]"""
import math, os, subprocess, sys

sys.argv, ARGS = sys.argv[:1] + ["640"], sys.argv[1:]
import chapters as C


def ts(x):
    x = int(math.floor(x)); return f"{x // 60}:{x % 60:02d}"


tl = C.timeline(); seg = {x["id"]: x for x in tl}; total = tl[-1]["start"] + tl[-1]["dur"]
if len(ARGS) > 1 and os.path.exists(ARGS[1]):
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", ARGS[1]],
                                 capture_output=True, text=True).stdout.strip())
chap = ["0:00 A girl, an axe and a lost painting"] + [f"{ts(seg[f'card{i}']['start'])} {C.TITLES[i]}" for i in range(1, 8)]
end0 = seg["end"]["start"]; el0 = max(math.ceil(end0), math.ceil(total - 20))

doc = f"""# YouTube upload: The Execution of Lady Jane Grey (Paul Delaroche, 1833)

Video: "Lady Jane Grey - Painting Review.mp4", {ts(total)}, 2560x1440. Voices: cedar (man) and marin (woman).

## Title (pick one)
1. A Flood Destroyed This Painting. Then Someone Unrolled It.  **(your choice)**
2. Lady Jane Grey: Queen for 9 Days, and the Painting That Got Her Death Wrong
3. The Execution of Lady Jane Grey: What the Painting Got Wrong

- **1:** the 45-year "destroyed" story is unique and is teased in the cold open. It has no search name, so the description starts with "Lady Jane Grey". Optional: add " | Lady Jane Grey" at the end (like your earlier titles) to help search. Phones may cut the end, which does no harm.
- **2:** has the search name and a strong hook, but it is long, and "9 days" is debated (the video says nine or thirteen).
- **3:** easy to find in search, but the least surprising.

## Description (paste as-is)

Lady Jane Grey was a teenage queen for about nine days, then beheaded at sixteen or seventeen. Nearly 300 years later a French painter turned her last minutes into one of Britain's best-loved paintings. And then the painting was believed destroyed for about 45 years, until someone found it rolled up and forgotten.

We follow Jane from the girl who read Plato to the crown nobody asked her to wear, and to her last day in the Tower of London. Then we look at Paul Delaroche's "The Execution of Lady Jane Grey" (1833, National Gallery, London): why a Frenchman painted an English girl, what he changed (the place, the scaffold, the white dress, the people), what is really true, and how a flood in 1928 nearly ended it. Was Jane a victim, a martyr, or a pawn? Tell us in the comments.

Chapters
{chr(10).join(chap)}

Sources
- National Gallery, London: The Execution of Lady Jane Grey, https://www.nationalgallery.org.uk/paintings/paul-delaroche-the-execution-of-lady-jane-grey
- National Gallery press release, "Painting History: Delaroche and Lady Jane Grey" (the 1928 flood and the 1973 rediscovery), https://www.nationalgallery.org.uk/about-us/press-and-media/press-releases-archive/painting-history-delaroche-and-lady-jane-grey
- London Museum, "The execution of Lady Jane Grey, 1554", https://www.londonmuseum.org.uk/collections/london-stories/execution-lady-jane-grey-1554/
- The Royal Household, Lady Jane Grey, https://www.royal.uk/lady-jane-grey
- Historic Royal Palaces, Lady Jane Grey, https://www.hrp.org.uk/tower-of-london/history-and-stories/lady-jane-grey/
- Eclectic Light, "The story in paintings: Paul Delaroche's horrible histories", https://eclecticlight.co/2016/04/08/the-story-in-paintings-paul-delaroches-horrible-histories/
- Wikipedia: The Execution of Lady Jane Grey (and the sources it cites)
- The Chronicle of Queen Jane (the account of the execution); Roger Ascham, The Scholemaster

Images
All paintings, prints and documents shown are public domain or CC0, via Wikimedia Commons and the Cleveland Museum of Art (CC0). Credits: Paul Delaroche, The Execution of Lady Jane Grey (1833), The Children of Edward (1831) and a self-portrait; the Streatham portrait of Lady Jane Grey (unknown artist, 1590s); Edward VI (attributed to William Scrots); Mary I (Antonis Mor); John Dudley, Duke of Northumberland (unknown artist); Henry VII (anonymous); Henry VIII (Hans Holbein the Younger); Elizabeth as a princess (presumably William Scrots); Edward VI's "devise for the succession"; Sir Thomas Wyatt the Younger (anonymous); The Tower, London (Wenceslaus Hollar, Cleveland Museum of Art, CC0); Liberty Leading the People (Eugene Delacroix); the executions of Louis XVI (Isidore Stanislas Helman after Charles Monnet) and Marie Antoinette (anonymous); Anatoly Demidov (Karl Bryullov); The Monarch of the Glen (Edwin Landseer); The Destruction of Pompeii and Herculaneum (John Martin); Distribution of Awards at the Salon of 1824 (Francois Joseph Heim). The family tree, the timelines, the Tower plan and the rolled-canvas animation are our own illustrations and are labelled on screen.

Music (YouTube Audio Library)
"Rapid Unscheduled Disassembly", "Frame-Dragging", "Level", "AETHER", "False Vacuum Decay", "EBB", "Laniakea" and "Red Shift" by Density & Time

Narration: AI voices (OpenAI "cedar" and "marin").

Subscribe to Painting Review for the stories behind the world's most famous paintings.

#LadyJaneGrey #ArtHistory #TudorHistory

## Tags
Lady Jane Grey, The Execution of Lady Jane Grey, Paul Delaroche, Delaroche, National Gallery London, Nine Days Queen, Jane Grey, Tudor history, Tower of London, Mary I, Edward VI, Guildford Dudley, Tate flood 1928, lost painting, painting explained, art history, history painting, famous paintings explained

## Pinned comment
Was Jane a victim, a martyr, or a pawn? And which detail in the painting surprised you most?

## End screen
- The end-screen layout starts at {ts(end0)}, and the video ends at {ts(total)}.
- End-screen elements can last at most 20 seconds, so start them at **{ts(el0)}**.
- Place two video elements over the boxes ("Watch next" and "More stories") and a Subscribe element over the logo.

## Upload settings
- **Altered or synthetic content:** No.
  - These are real paintings, prints and documents, with no AI images.
  - The illustrations are labelled on screen.
  - The two narration voices are AI-generated, and neither copies a real person.
- **Made for kids:** No.
- **Thumbnail:** you make it (see the prompts below).

## When to publish
- **Publish date: Sunday 13 December 2026** (your decision). That is afternoon in the UK and morning in the US, a good time for a long video.
- Post a Short only after this video is public.

## Thumbnail prompts
Rules for all three: 16:9, 1280x720 or 2560x1440. Big bold white uppercase text, a glowing ring, the bottom-right corner empty (YouTube's time badge sits there). No blood, no axe, no gore. Brand colours: cream #FBF1E5, dark brown #3E2416, orange #C4520F only as the accent. Use a real crop of the painting (public domain), and let the AI make only the background, so that the painting is never faked.

**A. "LOST 45 YEARS" (matches title 1, my pick)**
> YouTube thumbnail, 16:9. Dark moody background: a flooded museum basement, murky water at the bottom, a large painted canvas rolled into a tube leaning on wet stone, warm dim light from the left. On the right third place [the attached real crop of the blindfolded face of Lady Jane Grey from Delaroche's painting], sharp and well lit. A thin glowing orange (#C4520F) ring around the white blindfold. On the left, big bold white uppercase sans-serif text in two lines: "LOST" and "45 YEARS", with a soft dark-brown shadow. Cinematic, high contrast, readable at a very small size. Bottom-right corner empty. No blood, no axe, no gore.

**B. "QUEEN FOR 9 DAYS" (matches title 2)**
> YouTube thumbnail, 16:9. Dark stone-wall background of a Tudor palace, warm candle light. On the left place [the attached real crop of the Streatham portrait of Lady Jane Grey, face and shoulders]. A thin glowing orange ring around her face. On the right, a golden crown floating in the dark, with a faint ring of light. Big bold white uppercase text across the top right: "QUEEN FOR" and a very large "9 DAYS". Soft dark-brown shadow, high contrast, readable at a small size. Bottom-right corner empty. No blood, no gore.

**C. "WHAT'S WRONG HERE?" (matches title 3)**
> YouTube thumbnail, 16:9. Use [the attached real full image of Delaroche's painting], slightly darkened at the edges. Draw three thin glowing orange circles on it: the heavy dark stone arches in the background, the white dress, and the black-draped platform. Big bold white uppercase text at the top: "WHAT'S WRONG HERE?" with a soft dark-brown shadow. Cinematic, readable at a very small size. Bottom-right corner empty. No added blood, no gore.
"""
doc += '\n## Policy notes (checked 2026-12-13, rulebook section 17)\n- **Title 1 wording:** the painting was not really destroyed; it was believed destroyed for about 45 years. To avoid a "misleading metadata" problem, safer title: `A Flood "Destroyed" This Painting. Then Someone Unrolled It.` (quotes around Destroyed). Editing the title is in your Studio, I do not change it.\n- **AI use:** No (real paintings, labelled illustrations, Audio Library music, AI narration that does not copy a real person). It would be Yes if AI-made music or realistic AI images/video were used.\n- **Old John Martin uploads:** three uploads of the same painting (one 61 s, two with "Painting Review:" at the start of the title). For the future Partner Program review, set the weaker ones to private or unlisted. You decide, I do not touch them.\n'
os.makedirs(os.path.dirname(os.path.abspath(ARGS[0])), exist_ok=True)
open(ARGS[0], "w", encoding="utf-8").write(doc); print("wrote", ARGS[0]); print("\n".join(chap)); print("end", ts(end0), "elements", ts(el0), "total", ts(total))
