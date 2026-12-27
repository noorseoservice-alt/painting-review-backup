"""Shot plan for The Skating Minister. "on" phrases are matched to the narration, so pictures change on the right words.
Painting positions are in the painting's own pixels (5040 x 6101); other pictures use fractions (0-1)."""
UW, UH = 5040, 6101
def m(x, y, w): return (x / UW, y / UH, w / UW)
def f(im, x, y, w=0): return (x, y, w)
def V(on, a, b, *o, im="main", **k):
    q = (lambda v: m(*v)) if im == "main" else (lambda v: v); return dict(k="cam", on=on, im=im, a=q(a), b=q(b), o=list(o), **k)
def C(on, obj, a, b, title, note, side="left", mode="ring", im="main", **k):
    if im == "main":
        ob = (obj[0] / UW, obj[1] / UH, obj[2] / UW, obj[3] / UH); a, b = m(*a), m(*b)
    else:
        ob = obj
    return dict(k="call", on=on, c=dict(im=im, obj=ob, a=a, b=b, title=title, note=note, side=side, mode=mode), **k)
def F(on, im, *o, **k): return dict(k="fit", on=on, im=im, o=list(o), **k)
def CARD(on, who, text, quote=False, **k): return dict(k="card", on=on, who=who, text=text, quote=quote, **k)
def DATE(on, year, im="main", v=None, sub=None, **k): return dict(k="date", on=on, year=year, im=im, v=v or m(2520, 3300, 5040), sub=sub, **k)
def SPLIT(on, a, b, **k): return dict(k="split", on=on, parts=[a, b], **k)
def TL(on, im, v, pts, **k): return dict(k="timeline", on=on, im=im, v=v, pts=pts, **k)
def note(t, a, b="", side="right"): return ["note", t, a, b, side]
def badge(t, s): return ["badge", t, s]
def foot(t, s): return ["foot", t, s]

# places in the painting (pixels)
FACE_V, HEAD_V, ARMS_V = (3600, 1850, 1300), (3400, 1800, 2200), (3420, 2700, 1800)
TOP, MID, LOW = (2520, 2000, 5040), (2520, 3300, 5040), (2520, 4700, 5040)
UPPER = (3000, 2350, 3600)
FACE, HAT, ARMS = (3650, 1830, 210, 260), (3500, 1450, 480, 260), (3420, 2700, 340, 310)
CHEEK, CLOTH, ICE = (3700, 1800, 90, 80), (3560, 2130, 140, 180), (2650, 5690, 520, 150)
FIG = [2300, 3400, 1500, 2300]
SPLIT_SK = ("main", m(2520, 3300, 4500), "The skating minister")
GLEN = ("glengarry", (.40, .40, .95), "Glengarry")
SELF = ("raeburn_self", (.5, .42, .95), "Raeburn")
ARTOIS = ("danloux_artois", (.5, .32, .9), "Danloux")

P = {
"S0.1": [V("", (3420, 2750, 1500), (3200, 2900, 2600), fx=[(.2, "wind"), (.9, "glide")]), V("One leg stretches", (1900, 3900, 2900), (1300, 4000, 2400)), V("His face is calm", (3600, 1850, 1250), (3620, 1850, 950))],
"S0.3": [F("", "main", cx=.5), F("It has been printed", "main", note(.3, "Printed everywhere", "Posters, stamps, Christmas cards"), fx=[(.3, "paper")]), V("But for more than", MID, (2300, 3300, 4400), ["spot", .4, [FIG], .7], note(.9, "No record", "For more than 100 years", "left"))],
"S0.4": [DATE("", "1949", sub="Bought by the National Gallery of Scotland"), DATE("it cost five", "£525", sub="What the gallery paid"), DATE("And in 2005", "2005", sub="A senior curator in Edinburgh", fx=[(0, "hit")]), V("the name on the label", (2520, 3300, 5040), (2700, 3000, 3600), note(.3, "The name on the label", "Was it wrong?", "left"), fx=[(.2, "whoosh")]), V("may not have been", (3600, 1850, 1600), (3600, 1850, 1200))],
"S0.5": [F("", "main", note(.3, "Reverend Robert Walker Skating on Duddingston Loch", "Its title at the Scottish National Gallery, Edinburgh")), F("Most people", "main", note(.2, "The Skating Minister", "What most people call it")), V("we first need", (3600, 1850, 2200), (3600, 1850, 1300))],

"S1.1": [DATE("", "1755", v=m(3600, 1900, 1800), sub="Born in Monkton, Ayrshire"), V("His father was", (3600, 1850, 1300), (3300, 2300, 2600), note(.3, "A family of ministers", "His father and his grandfather", "left"))],
"S1.2": [DATE("", "1760", im="kolf", v=(.5, .5, 1), sub="The family moves to Rotterdam"), V("as minister of the Scots", (.35, .62, .75), (.62, .62, .75), note(.2, "Holland", "Rotterdam, in the Dutch Republic"), im="kolf")],
"S1.3": [V("", (.30, .62, .62), (.70, .64, .62), im="avercamp"), V("Dutch painters", (.5, .55, 1), (.5, .58, .85), note(.3, "Hendrick Avercamp", "Winter landscape, about 1608"), im="avercamp"), V("It is very likely", (3600, 1850, 1700), (3300, 2500, 3200), badge(.3, "VERY LIKELY"))],
"S1.6": [DATE("", "1784", im="edinburgh_prospect", v=(.5, .45, 1), sub="Minister of the Canongate Kirk, Edinburgh"), V("on the street that runs", (.80, .48, .5), (.36, .48, .5), note(.5, "The Canongate", "From the castle down to Holyrood", "left"), im="edinburgh_prospect", fx=[(.4, "tick")])],
"S1.8": [V("", (3600, 1850, 1500), (3600, 1850, 1150), ["words", "He joined the Royal", ["Royal Company of Archers", "Royal Society of Edinburgh", "Edinburgh Skating Club"], 1.8], fx=[("He joined the Royal", "tick"), ("He was a fellow", "tick"), ("And in January", "tick")]), DATE("he was admitted", "1780", v=m(2520, 4700, 5040), sub="January: he joins the Edinburgh Skating Club")],
"S2.1": [DATE("", "1740s", im="lees_duddingston", v=(.5, .5, 1), sub="The Edinburgh Skating Club is founded"), V("It is often said", (.5, .55, 1), (.45, .6, .72), note(.3, "One of the first", "Skating clubs anywhere (often said)", "left"), foot(.6, "Skating at Duddingston: Charles Lees, 1853"), im="lees_duddingston")],
"S2.3": [V("", MID, (2500, 3900, 3600)), dict(k="hats", on="a new member", im="none", o=[["circle", "a complete circle", 0], ["circle", "on each foot", 1], ["hat", "jump over a hat", 1], ["hat", "Then over two", 2], ["hat", "Then over three", 3]], fx=[("a complete circle", "tick"), ("on each foot", "tick"), ("jump over a hat", "low"), ("Then over two", "low"), ("Then over three", "low")])],
"S2.4": [V("", (.5, .55, 1), (.5, .6, .85), foot(.4, "Charles Lees, Skaters: Duddingston Loch by Moonlight, 1857. Fleming Collection"), im="lees_moon"), V("long, smooth curves", (.80, .76, .45), (.86, .78, .32), note(.3, "Control, not speed", "An early kind of figure skating", "left"), im="lees_moon")],
"S2.5": [F("", "main", cx=.5), C("His arms are folded", ARMS, UPPER, ARMS_V, "Arms folded", "A pose for long, easy glides")],
"S2.9": [CARD("", "THE GALLERY LABEL", "Sir Henry Raeburn", foot="1756 to 1823", fx=[(0, "paper")])],

"S3.1": [DATE("", "1756", im="raeburn_self", v=(.5, .4, 1), sub="Born in Stockbridge, near Edinburgh"), F("He lost both", "raeburn_self", note(.3, "Henry Raeburn", "Orphaned young. A goldsmith's apprentice at 15"))],
"S3.2": [V("", (.5, .38, .8), (.5, .36, .55), note(.4, "Miniatures first", "Largely self-taught"), im="raeburn_self", fx=[(.3, "brush")]), F("By his twenties", "drummond", note(.3, "Portraits in oil", "The Drummond Children, by Raeburn"))],
"S3.3": [TL("", "raeburn_self", (.5, .45, 1), [("1784", "Rome"), ("1786", "Back in Edinburgh")], fx=[(.2, "tick"), (2.4, "tick")]), V("the leading portrait", (.5, .45, 1), (.5, .45, .8), note(.4, "Scotland's leading portrait painter", "For almost forty years", "left"), im="edinburgh_prospect"), V("Judges, lords", (.45, .38, .95), (.42, .30, .62), note(.4, "If you mattered", "Raeburn painted you", "left"), foot(.6, "Henry Raeburn, Colonel Alastair Ranaldson Macdonell of Glengarry, 1812. Scottish National Gallery"), im="glengarry"), TL("He was knighted", "raeburn_self", (.5, .45, 1), [("1822", "Sir Henry Raeburn"), ("1823", "Dies")], fx=[(.2, "tick"), (1.6, "tick")])],
"S3.5": [F("", "glengarry", note(.4, "Colonel Alastair Macdonell of Glengarry", "Henry Raeburn")), V("Light falling hard", (.42, .34, .95), (.42, .35, .88), ["ring", .2, [.452, .262, .06, .04]], ["tag", .5, [.64, .262], "Hard light on the face"], ["ring", "Loose, bright", [.42, .48, .12, .06]], ["tag", "Loose, bright", [.42, .555], "Loose, bright strokes"], im="glengarry", fx=[(.2, "tick"), ("Loose, bright", "tick")])],
"S3.6": [SPLIT("", SELF, ("main", m(3500, 2200, 3000), "Walker")), dict(k="letter", on="In a will", im="none", head="Walker's will, 1798 (summary)", lines=["Nine trustees for my estate.", "One of them: Henry Raeburn."], o=[badge(.3, "WALKER'S WILL"), ["typed", "In a will", 0], ["typed", "named Raeburn", 1]], fx=[(0, "paper"), ("In a will", "type"), ("named Raeburn", "type")])],
"S3.7": [F("", "main", cx=.5), SPLIT("But now put", GLEN, SPLIT_SK), V("The small size", (2520, 3300, 5040), (2520, 3200, 4600), ["words", .1, ["Small", "Careful drawing", "Soft, even light", "In motion"], 1.3], fx=[(.2, "tick"), (1.5, "tick"), (2.8, "tick"), (4.1, "tick")]), V("It does not look", (3600, 1850, 1800), (3600, 1850, 1300))],
"S3.8": [V("", MID, (2300, 3400, 4400), ["spot", .5, [FIG], .88])],

"S4.1": [DATE("", "1808", v=m(3600, 1900, 1800), sub="Robert Walker dies"), TL("According to his family", "main", m(2520, 3300, 5040), [("Jean", "His widow"), ("A daughter", ""), ("A granddaughter", ""), ("Beatrix Scott", "Great-granddaughter")], ys=52, o=[badge(.3, "FAMILY ACCOUNT")], fx=[(.2, "tick"), (2.5, "tick"), (4.8, "tick"), (7.1, "tick")])],
"S4.3": [DATE("", "1914", sub="For sale at Christie's, London"), CARD("It did not reach", "CHRISTIE'S, 1914", "Unsold. It goes back home."), CARD("According to later", "A CRITIC'S PRIVATE NOTE", "Not a Raeburn", foot="Found by later research", fx=[(0, "low")])],
"S4.4": [DATE("", "1926", sub="Sold privately for £700 to Miss Lucy Hume"), CARD("A lawyer's letter", "A TYPED NOTE", "From Beatrix Scott", foot="The main written evidence for the story", fx=[(0, "paper")])],
"S4.5": [dict(k="letter", on="", im="none", head="What the typed note says (summary)", lines=["Painted by Raeburn in 1784.", "Raeburn thought it his masterpiece.", "Given by Raeburn to the widow."], o=[badge(.3, "FAMILY ACCOUNT"), ["typed", "she wrote that", 0], ["typed", "That Raeburn himself", 1], ["typed", "And that after", 2]], fx=[("she wrote that", "tick"), ("That Raeburn himself", "tick"), ("And that after", "tick")])],
"S4.6": [TL("", "main", m(2520, 3300, 5040), [("1784", "Raeburn leaves for Rome"), ("About 1795", "The gallery's date")], fx=[(.2, "tick"), (5.5, "hit")])],
"S4.7": [DATE("", "1949", sub="Christie's again: a sale of sporting pictures"), V("The new director", (2520, 3000, 5040), (2700, 2600, 4200), note(.3, "Ellis Waterhouse", "Director, National Gallery of Scotland", "left")), CARD("The gallery bought", "1949", "Bought for £525", foot="National Gallery of Scotland")],

"S5.1": [DATE("", "2005", sub="Stephen Lloyd, Scottish National Portrait Gallery", fx=[(0, "hit")]), CARD("made his case", "THE BURLINGTON MAGAZINE", "A new argument", foot="One of the most respected art journals"), CARD("He argued", "STEPHEN LLOYD'S ARGUMENT", "Not Raeburn, but Henri-Pierre Danloux")],
"S5.2": [F("", "danloux_duthe", note(.4, "Henri-Pierre Danloux", "French portrait painter, born 1753")), DATE("in 1792", "1792", im="danloux_duthe", v=(.5, .4, 1), sub="Danloux settles in London")],
"S5.3": [DATE("", "1796–98", im="edinburgh_prospect", v=(.5, .45, 1), sub="Danloux in Edinburgh"), F("The younger brother", "danloux_artois", note(.3, "The Comte d'Artois", "Painted by Danloux")), V("at the Palace of Holyrood", (.40, .50, .55), (.34, .50, .45), note(.3, "The Palace of Holyrood", "Home of the exiled prince", "left"), im="edinburgh_prospect"), V("Danloux came to paint", (.5, .45, .9), (.5, .3, .6), im="danloux_artois")],
"S5.6": [dict(k="sizes", on="", im="none", title="LLOYD'S REASON 1: THE SIZE", items=[("glengarry", 242, 151, "A Raeburn full-length", "Glengarry, 242 × 151 cm"), ("main", 76, 64, "The Skating Minister", "76 × 64 cm")], fx=[(.3, "swell"), (1.2, "tick")]), dict(k="weave", on="Its canvas has", fx=[(.3, "tick"), (1.7, "tick")]), V("The cracks in the paint", (1100, 2900, 1500), (1100, 2900, 1100), note(.3, "The cracks", "Unlike Raeburn's other oils")), SPLIT("And the style", GLEN, SPLIT_SK, foot="Cool, even light, little shadow")],
"S5.9": [CARD("", "ONE BIG PROBLEM", "No document links Danloux to this painting", fx=[(0, "low")]), CARD("Danloux kept", "DANLOUX'S JOURNAL", "Walker: not mentioned", fx=[(0, "paper")])],
"S5.10": [F("", "main", cx=.5), CARD("The label was changed", "THE GALLERY LABEL", "Sir Henry Raeburn", foot="Now with a line about the new research", fx=[(0, "paper")]), CARD("The gallery's director", "MICHAEL CLARKE, GALLERY DIRECTOR", "“Circumstantial”", True, foot="Though he admitted he was “wavering”")],
"S5.11": [V("", MID, (2520, 3000, 4600)), dict(k="xray", on="Then Lloyd came back", phase="tease", fx=[(.3, "scan")])],

"S6.2": [dict(k="xdiag", on="", im="none", cue={"beams": .5, "lead": "but not through lead", "film": "it shows up bright"}, fx=[(.4, "scan"), ("but not through lead", "hit"), ("it shows up bright", "swell")])],
"S6.3": [V("", (.38, .27, .8), (.38, .26, .55), badge(.3, "ACCORDING TO LLOYD"), foot(.3, "Henry Raeburn, Colonel Alastair Ranaldson Macdonell of Glengarry, 1812. Scottish National Gallery"), im="glengarry"), dict(k="xglen", on="a rough, quick layer", im="glengarry", o=[badge(.2, "ACCORDING TO LLOYD")], fx=[(.3, "scan")])],
"S6.4": [dict(k="xray", on="", phase="scan", im="main", o=[badge(.2, "LLOYD'S REPORT")], fx=[(.4, "scan")]), dict(k="xray", on="But not in the face", phase="hold", im="main", o=[["ring", .3, list(FACE)], note("He called this", "“Utterly alien”", "Lloyd: not how Raeburn worked", "left")], fx=[(.2, "hit")])],
"S6.6": [F("", "main", cx=.5), CARD("The strongest of them", "THE OTHER SIDE", "Duncan Thomson", foot="Former director, Scottish National Portrait Gallery"), DATE("He had already answered", "2006", sub="Thomson replies in The Burlington Magazine")],
"S6.7": [V("", MID, TOP, badge(.3, "THE DEFENDERS' VIEW")), C("The angle of the hat", HAT, TOP, HEAD_V, "The hat", "Its angle was changed"), C("Lines scratched", ICE, LOW, (2600, 5500, 2400), "Scratched lines", "Made with the end of the brush", side="right"), V("The scuffed pink", HEAD_V, (3560, 2000, 1500), ["ring", .3, list(CHEEK)], ["tag", .5, [3700, 1640], "Scuffed pink"], ["ring", "And the way the black", list(CLOTH)], ["tag", "And the way the black", [3560, 2380], "Coat through the neckcloth"], fx=[(.3, "tick"), ("And the way the black", "tick")])],
"S6.8": [dict(k="xray", on="", phase="hold", im="main", o=[badge(.2, "THOMSON'S REPLY")]), F("And a small size", "main", note(.3, "A private picture?", "Of a friend"))],
"S6.10": [F("", "main", badge(.3, "MUSEUM VIEW"), note(.5, "Sir Henry Raeburn", "The gallery's attribution today")), CARD("In 2022", "THE GALLERY, 2022", "No “concrete or convincing” evidence", foot="To change the attribution")],
"S6.11": [V("", MID, (2400, 3300, 4400), ["spot", .5, [FIG], .6]), CARD("the one thing", "STILL MISSING", "A letter, a bill, or a diary entry", foot="From the 1790s, naming the painter", fx=[(0, "low")])],

"S7.1": [V("", (3600, 1850, 1700), (3600, 1850, 1200), ["words", "The family said", ["The family's word", "The skating club", "Even Lloyd agrees"], 1.5], fx=[("The family said", "tick"), ("he was a member", "tick"), ("and even Lloyd", "tick")])],
"S7.2": [SPLIT("", ("raeburn_self", (.5, .42, .95), "Trusted by Walker"), ("danloux_artois", (.5, .32, .9), "In Edinburgh, 1796–98")), CARD("And we know that", "THE ONLY LINK TO RAEBURN", "A family memory", foot="Written down more than 100 years later", fx=[(0, "paper")])],
"S7.3": [F("", "main", cx=.5), SPLIT("Is this a bold", ("raeburn_self", (.5, .42, .95), "Raeburn?"), ("danloux_artois", (.5, .32, .9), "Danloux?"), fx=[(0, "low")]), V("painting a local minister", (3600, 1850, 1800), (3600, 1850, 1300))],
"S7.6": [V("", (.5, .55, 1), (.5, .6, .82), im="lees_duddingston"), F("Just a minister", "main", cx=.5)],
"S7.7": [dict(k="end", on="")],
}
