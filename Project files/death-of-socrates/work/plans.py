"""Shot plans for the ten chapters. Every cue is a phrase in narration.txt, timed from the real voice."""
RED = lambda x, y: (x / 3896, y / 2559)
PLATO, PHEAD, PHANDS = (.245, .60), RED(1010, 1230), RED(790, 1670)
HAND, CUP, FINGER, SFACE = RED(2000, 1110), RED(2045, 1175), RED(2715, 790), RED(2490, 940)
JFACE, ANKLE, SHACKLE, LYRE = RED(1490, 1080), RED(1915, 1583), RED(2055, 2305), RED(1930, 1470)
CRITO, CHAND, OWL, GREEK = RED(2930, 1250), RED(2505, 1570), RED(3233, 2062), RED(3279, 2056)
STAIRS, WAVE, IRON, LD = RED(740, 1030), RED(800, 1040), RED(3180, 330), RED(952, 2015)
SCROLL, PEN, INK = RED(890, 2265), RED(952, 2190), RED(865, 2190)
WIDE = (.5, .50, 1.0)
P = lambda xy, w: (xy[0], xy[1], w)


def build(E):
    """E = the chapters module (helpers live there)."""
    CH, paint, SIDE, CARD, RING, SPOT, FOCUS, LIST, ROW = E.CH, E.paint, E.SIDE, E.CARD, E.RING, E.SPOT, E.FOCUS, E.LIST, E.ROW
    RW, RS, RL, CREDIT, CB, CV, BOT, D, s = E.RW, E.RS, E.RL, E.CREDIT, E.CB, E.CV, E.BOT, E.D, E.s
    TOP = s(130)

    def plan1(c, dur):
        """Cold open: something is wrong at the end of the bed."""
        s2, s3, cell, tea, fr = c("S1.2"), c("S1.3"), c("S1.3", "A prison cell"), c("S1.3", "An old teacher"), c("S1.3", "His friends")
        left, old, cry, lis = c("S1.4"), c("S1.4", "An old man in gray"), c("S1.4", "He isn't crying"), c("S1.4", "He isn't even")
        s5, once, s6, look = c("S1.5"), c("S1.5", "everything behind"), c("S1.6"), c("S1.6", "First, look")
        return [paint(0, [(0, WIDE, 0), (.1, (.5, .50, .90), 7.0), (cell - .2, (.36, .42, .72), 2.0), (tea - .2, (.62, .44, .44), 1.5), (fr - .2, (.83, .46, .42), 1.4),
                          (left - .1, (.36, .56, .62), 1.5), (old - .1, P(PLATO, .42), 1.4), (cry - .1, P(PHEAD, .24), 1.6), (s5 - .2, (.27, .55, .40), 2.2),
                          (once, (.42, .50, .84), 3.2), (look - .15, P(HAND, .28), 1.4)], [
            SPOT(PLATO, old, s6 - .3, .60),
            CH(.6, s2 - .4, "One of these men was not in the room", serif=True, size=64), CH(s2, s3 - .3, "The painter knew it", serif=True, size=64),
            CH(cell, tea - .25, "A prison cell"), CH(tea, fr - .25, "A teacher, about to drink poison"), CH(fr, left - .3, "His friends are falling apart"),
            CH(left + .2, old - .2, "Look left", serif=True, size=64), CH(cry, lis - .1, "He isn't crying"), CH(lis, s5 - .3, "He isn't even listening"),
            CH(s5 + .1, once - .2, "The man who shouldn't be here", serif=True, size=64), CH(once + .2, s6 - .3, "Who is he?", serif=True, size=64)])]

    def plan2(c, dur):
        """The hand and the cup."""
        nl, s2, yr, sen, gods, yng, hem = c("S2.1", "and he isn't"), c("S2.2"), c("S2.2", "in three"), c("S2.2", "The city has"), c("S2.2", "for disrespecting"), c("S2.2", "and corrupting"), c("S2.2", "That cup")
        s3, up, oth, pas = c("S2.3"), c("S2.3", "One hand points"), c("S2.3", "the other drifts"), c("S2.3", "as if someone")
        s4, gap, met, arm, fin = c("S2.4"), c("S2.4", "worked hard"), c("S2.4", "When the Metropolitan"), c("S2.4", "the arm had"), c("S2.4", "And two of")
        s5, rel, s6, wants, mind = c("S2.5"), c("S2.5", "and let"), c("S2.6"), c("S2.6", "But a stretched"), c("S2.6", "This one has")
        return [
            paint(0, [(0, P(HAND, .28), 0), (nl - .1, (.575, .41, .32), 1.5), (s2, (.62, .44, .50), 2.4), (hem - .2, (.515, .45, .24), 1.6), (s3 - .1, (.61, .42, .42), 1.8),
                      (up - .1, (.68, .34, .30), 1.3), (oth - .1, (.535, .43, .28), 1.6), (pas, (.50, .455, .34), 3.0)], [
                CH(.3, nl - .2, "Right above the cup"), CH(nl, s2 - .3, "He isn't looking at it"),
                FOCUS(yr, sen - .35, "399 BC", "Socrates, in Athens", 180),
                CH(sen, gods - .2, "The city sentences him to death"), CH(gods, yng - .2, "For disrespecting its gods"), CH(yng, hem - .3, "And corrupting the young"),
                RING(CUP, .030, hem + .1, s3 - .3, "Hemlock", "left"), CH(s3 + .1, up - .2, "He is still talking"),
                CH(up + .1, oth - .2, "One hand points up"), CH(oth + .1, s4 - .3, "The other drifts toward the poison")]),
            (s4 - .2, "img", CB("david_self_1794", met - s4 + 1, .31, .80, 3), [
                SIDE(s4 + .1, met - .3, [RW("Jacques-Louis", 92), RW("David", 92, 8), RS("The painter", 48, 26)], cx=.68, cy=.45),
                CREDIT(gap - 1.0, met - .2, "Jacques-Louis David, Self-Portrait, 1794 (Louvre)")]),
            paint(met - .2, [(met - .2, WIDE, 0), (met, (.545, .44, .30), 3.0), (arm - .2, (.535, .435, .205), 1.8), (fin - .1, (.522, .435, .165), 1.6), (s5 - .1, (.530, .435, .20), 1.8), (s6 - .1, (.545, .44, .32), 2.6), (mind, (.60, .41, .44), 3.0)], [
                CH(met + .3, arm - .3, "The Met in New York scanned it"), D.ARM(arm, fin, s5, rel, s6 + .3),
                CH(arm + .2, fin - .2, "At first, the arm was closer to the cup"), CH(fin + .2, s5 - .3, "Two fingers were stretched out more"),
                CH(s5, rel - .15, "He pulled it back"), CH(rel, s6 - .1, "And let the fingers relax"),
                CH(wants, mind - .2, "A stretched hand wants something"), CH(mind, dur - .3, "This one has made up its mind", serif=True, size=60)])]

    def plan3(c, dur):
        """The man in red."""
        s2, cov, s3, arm, rest = c("S3.2"), c("S3.2", "and covering"), c("S3.3"), c("S3.3", "His arm"), c("S3.3", "The rest of him")
        s4, nob, tears, walks = c("S3.4"), c("S3.4", "He calls"), c("S3.4", "Then he bursts"), c("S3.4", "and walks out")
        return [paint(0, [(0, (.42, .55, .62), 0), (.1, (.42, .52, .52), 3.0), (s2 - .1, (.485, .465, .30), 1.5), (cov - .1, P(JFACE, .22), 1.2), (s3 - .1, (.40, .62, .70), 1.8),
                          (arm - .1, (.47, .475, .32), 1.5), (rest - .1, (.38, .58, .55), 1.6), (s4 - .1, P(JFACE, .34), 2.4), (tears - .1, P(JFACE, .20), 1.6), (walks, (.38, .52, .46), 3.0)], [
            SPOT((.40, .56), .2, s4, .45), CH(.3, s2 - .3, "The one who has to give it to him"), CH(s2, cov - .15, "He holds out the cup"), CH(cov, s3 - .3, "And covers his eyes"),
            CH(s3 + .1, arm - .2, "Look how his body is twisted"), CH(arm, rest - .2, "His arm is doing the job"), CH(rest, s4 - .3, "The rest of him is trying to leave"),
            CH(s4, nob - .5, "In the story, the jailer breaks down"),
            CARD(nob + .1, tears - .4, [RL("THE JAILER TO SOCRATES"), RW("The noblest and gentlest man", 84, 30), RW("who ever came to this place", 84, 8)]),
            CH(tears, dur, "He bursts into tears, and walks out")])]

    def plan4(c, dur):
        """The ankle."""
        jst, red, s2, ly, off = c("S4.1", "Just above"), c("S4.1", "there are faint"), c("S4.2"), c("S4.2", "It's lying"), c("S4.2", "They've only")
        s3, hurt, s4, ch, sit, rub, say, pl = c("S4.3"), c("S4.3", "is also"), c("S4.4"), c("S4.4", "The chains"), c("S4.4", "he sits up"), c("S4.4", "he rubs"), c("S4.4", "And he says"), c("S4.4", "that pleasure")
        return [paint(0, [(0, (.56, .50, .55), 0), (.1, (.50, .60, .34), 1.8), (jst - .1, P(ANKLE, .19), 1.5), (s2 - .1, (.50, .75, .50), 1.6), (ly - .1, P(SHACKLE, .26), 1.4), (off, (.48, .885, .34), 3.0),
                          (s3 - .1, P(SFACE, .26), 1.8), (hurt - .1, (.50, .60, .26), 1.6), (s4 - .1, (.55, .55, .62), 2.6), (rub - .1, (.52, .58, .34), 1.8), (say - .1, (.60, .44, .48), 2.4), (pl, (.63, .38, .30), 5.0)], [
            CH(.2, jst - .2, "Now go down to his leg"), RING(ANKLE, .019, red - .1, s2 - .2, "Faint touches of red", "left"), CH(s2, ly - .1, "From the shackle"),
            RING(SHACKLE, .034, ly + .1, s3 - .5, "Open, on the floor", "right"), CH(off, s3 - .3, "They have only just taken it off"),
            CH(s3, hurt - .15, "The calmest man in the room"), CH(hurt, s4 - .3, "Is the one who has been hurt"), CH(s4 + .1, ch - .3, "Straight from the book behind this scene"),
            ROW([(ch, "The chains come off"), (sit, "He sits up"), (rub, "He rubs his leg")], say + .7),
            CARD(say + 1.5, dur - .5, [RL("SOCRATES SAYS HOW STRANGE IT IS"), RW("Pleasure and pain", 100, 30), RW("always seem to follow each other", 72, 10)])])]

    def plan5(c, dur):
        """The lyre."""
        ins, s2, dan, s3, s4 = c("S5.1", "A musical"), c("S5.2"), c("S5.2", "And it's"), c("S5.3"), c("S5.4")
        soul, one, wif, bea, see, brk, gone = c("S5.4", "He's spent"), c("S5.4", "Then one"), c("S5.4", "what if"), c("S5.4", "The music is beautiful"), c("S5.4", "and you can't"), c("S5.4", "But break"), c("S5.4", "and the music is gone")
        s5, s6, ser, fing, case = c("S5.5"), c("S5.6"), c("S5.6", "He takes"), c("S5.6", "So that raised"), c("S5.6", "He's still")
        return [paint(0, [(0, (.52, .57, .42), 0), (.1, (.50, .57, .32), 3.0), (ins - .1, P(LYRE, .22), 1.6), (dan, (.49, .575, .195), 3.5), (s3 - .1, (.525, .455, .22), 1.2), (s4 - .1, (.60, .42, .42), 1.8),
                          (one - .1, (.86, .43, .34), 1.8), (wif - .1, (.495, .52, .26), 1.8), (see, (.495, .505, .29), 4.0), (gone, (.485, .56, .20), 1.8), (s5 - .1, (.62, .46, .60), 2.2),
                          (s6 - .1, P(SFACE, .26), 2.2), (fing - .1, (.675, .335, .28), 1.4), (case, (.63, .42, .52), 3.5)], [
            CH(.4, ins - .2, "What is this doing in a prison?"), RING(LYRE, .034, s2, s3 - .35, "A lyre", "right"), CH(dan, s3 - .3, "The most dangerous thing on the bed"),
            CH(s3, s4 - .3, "More dangerous than the poison?", serif=True, size=60), CH(s4, soul - .1, "To his argument, yes"), CH(soul + .2, one - .2, "All day he has argued that the soul lives on"),
            CH(one, wif - .2, "Then one friend asks"), D.MUSIC(wif + .3, brk + .3, s5), CH(wif, bea - .2, "What if the soul is like the music from a lyre?"),
            CH(bea, see - .1, "Beautiful"), CH(see, brk - .2, "You can't see it or touch it"), CH(brk, gone - .1, "Break the lyre"), CH(gone, s5 - .2, "And the music is gone", serif=True, size=60),
            CH(s5 + .1, s6 - .3, "On his last day"), CH(s6, ser - .15, "He doesn't get angry"), CH(ser, fing - .2, "He takes the question seriously"),
            RING(FINGER, .030, fing + .1, case - .1, "Not a goodbye", "left"), CH(case, dur, "He is still making his case", serif=True, size=60)])]

    def plan6(c, dur):
        """The friend, and the owl."""
        hold, lg, s2, plan_, esc, s3 = c("S6.1", "He's just"), c("S6.1", "with a hand"), c("S6.2"), c("S6.2", "He had a plan"), c("S6.2", "The escape"), c("S6.3")
        s4, brk, bec = c("S6.4"), c("S6.4", "He wasn't going"), c("S6.4", "because")
        s5, sq, owl, s6, gr, of, s7, stamp = c("S6.5"), c("S6.5", "There's a small"), c("S6.5", "Inside it"), c("S6.6"), c("S6.6", "And the Greek"), c("S6.6", "of the Athenians"), c("S6.7"), c("S6.7", "is sitting on")
        return [
            paint(0, [(0, (.74, .56, .60), 0), (.1, (.73, .54, .46), 3.0), (lg - .5, (.665, .605, .26), 1.6)], [
                CH(.2, hold - .1, "One man isn't arguing"), CH(hold, lg - .3, "He is just holding on"), RING(CHAND, .032, lg, s2 - .3, "A hand on his leg", "left")]),
            (s2 - .2, "img", CB("david_study_crito", s3 - s2 + 1, .31, .80, 6), [
                SIDE(s2 + .1, plan_ - .3, [RW("Crito", 120), RS("His old friend", 50, 22)], cx=.68, cy=.45), SIDE(plan_, esc - .25, [RW("He had a plan", 88), RS("to get Socrates out of prison", 48, 22)], cx=.68, cy=.45),
                SIDE(esc, s3 - .3, [RW("The escape", 96), RW("was ready", 96, 8)], cx=.68, cy=.45), CREDIT(s2 + .4, s3 - .3, "Jacques-Louis David, study for Crito, about 1786 (The Met)")]),
            paint(s3 - .2, [(s3 - .2, (.69, .44, .34), 0), (s3, P(SFACE, .24), 1.6), (s4 - .1, (.62, .47, .62), 2.6), (brk - .1, (.69, .45, .36), 2.4), (s5 - .1, (.80, .70, .46), 1.8), (sq - .1, P(OWL, .20), 1.6), (owl - .1, P(OWL, .13), 1.6),
                           (gr - .1, (.836, .803, .115), 1.6), (s7 - .1, (.77, .62, .60), 2.6), (stamp, (.815, .75, .36), 2.4)], [
                CH(s3, s4 - .3, "Socrates said no", serif=True, size=64), CH(s4 + .1, brk - .2, "He had lived under the laws of Athens all his life"), CH(brk, bec - .1, "He would not break them now"), CH(bec, s5 - .2, "Because they had gone against him"),
                D.BRIGHT(sq - .3, s7 + .2, 1.1), CH(s5, sq - .2, "Look at what Crito is sitting on"), RING(OWL, .026, sq + .1, s6 - .3, "An owl", "left"), CH(s6, gr - .2, "The symbol of Athens"),
                CH(gr, of - .1, "The Greek letters seem to say"), CH(of, s7 - .3, "“Of the Athenians”", serif=True, size=64), CH(s7, stamp - .2, "The friend who wanted to break him out"), CH(stamp, dur, "Sits on the city's own stamp", serif=True, size=60)])]

    def plan7(c, dur):
        """The people on the stairs."""
        ppl, s2, hd, bye = c("S7.1", "There are people"), c("S7.2"), c("S7.2", "with a hand"), c("S7.2", "Like a last")
        s3, cant, und, wom, chi, s4, s5, rch, s6 = c("S7.3"), c("S7.3", "And here's"), c("S7.3", "Under the paint"), c("S7.3", "A woman"), c("S7.3", "carrying"), c("S7.4"), c("S7.5"), c("S7.5", "and reaching"), c("S7.6")
        s7, bk, cries, home, s8, cov, s9, oth, win, ptd, iron = c("S7.7"), c("S7.7", "But in the book"), c("S7.7", "She cries"), c("S7.7", "and Socrates asks"), c("S7.8"), c("S7.8", "and then he covered"), c("S7.9"), c("S7.9", "He took out"), c("S7.9", "There was going"), c("S7.9", "He painted over"), c("S7.9", "and left")
        s10, noc, cold = c("S7.10"), c("S7.10", "No child"), c("S7.10", "Every time")
        return [
            paint(0, [(0, (.38, .50, .80), 0), (.1, (.24, .42, .46), 3.6), (ppl - .2, P(STAIRS, .22), 2.0), (s2 - .1, (.205, .405, .135), 1.6), (bye, (.205, .41, .19), 3.5), (s3 - .1, P(STAIRS, .24), 2.0), (cant, (.19, .40, .17), 3.0), (und - .1, (.182, .392, .15), 2.0),
                      (s4 - .1, (.186, .387, .115), 1.4), (s6 - .1, (.26, .43, .32), 2.6), (s7 - .1, (.19, .40, .18), 2.4), (cries - .1, (.182, .392, .14), 2.4), (home, (.22, .43, .26), 3.5), (s8 - .1, (.186, .392, .15), 1.6), (cov, (.19, .40, .19), 3.2)], [
                D.BRIGHT(ppl - .6, s9 + 9, .75, None), CH(.2, ppl - .2, "Through the arch, all the way back"), CH(ppl, s2 - .3, "People on the stairs"),
                RING(WAVE, .020, hd, s3 - .4, "A hand up", "right"), CH(bye, s3 - .3, "Like a last goodbye"), CH(s3, cant - .2, "Usually said to be his family"), CH(cant, und - .2, "Here is what you can't see"),
                CH(und, wom - .2, "Under the paint: two more people"), D.HIDDEN(wom, chi, s5, rch, cov + .1), CH(wom, chi - .1, "A woman in a cloak"), CH(chi, s4 - .1, "Carrying a child"),
                CH(s5, rch - .15, "One hand holds her neck"), CH(rch, s6 - .3, "The other reaches back"), CH(s6, s7 - .3, "Back toward the cell", serif=True, size=60),
                CH(s7, bk - .2, "The museum can't be certain who they are"), CH(bk, cries - .2, "In the book, his wife is there with their child"), CH(cries, home - .2, "She cries out"), CH(home, s8 - .3, "Socrates asks for someone to take her home"),
                CH(s8, cov - .1, "David painted them"), CH(cov, s9 - .1, "And then he covered them up", serif=True, size=60)]),
            (s9 - .1, "img", CV("david_study_1786", (.62, .45, .95), (.76, .16, .50), win - s9 + .5), [
                CH(s9 + .1, oth - .2, "We don't know why", y=TOP), CH(oth, win - .1, "He took out other things too", y=TOP), CREDIT(s9 + .3, win + 2.2, "Jacques-Louis David, study, about 1786 (The Met)"),
                E.IMG_RING(1130 / 1500, .012, .075, win + .2, win + 2.9), CH(win, win + 2.4, "A round window", y=s(640), serif=True, size=60)]),
            paint(win + 2.5, [(win + 2.5, (.72, .22, .62), 0), (win + 2.6, (.79, .17, .42), 2.4), (iron - .1, P(IRON, .26), 1.8), (s10 - .1, (.60, .40, .84), 3.0), (noc - .1, (.24, .42, .36), 1.6), (cold - .1, (.5, .5, 1.0), 3.0)], [
                D.BRIGHT(ptd, s10 + .3, .9, None), D.WINDOW(win + 2.4, ptd), CH(win + 2.8, ptd - .2, "Up on the wall behind Socrates"), CH(ptd, iron - .1, "He painted over it"), RING(IRON, .026, iron + .1, s10 - .3, "An iron ring", "left"),
                CH(s10, noc - .1, "No window", serif=True, size=64), CH(noc, cold - .1, "No child", serif=True, size=64), E.COLD(cold, dur + 2), CH(cold, dur, "The room got colder", serif=True, size=64)])]

    def plan8(c, dur):
        """The man who wasn't there."""
        s2, s3, stu, wro, most, s4 = c("S8.2"), c("S8.3"), c("S8.3", "He was a student"), c("S8.3", "and he wrote"), c("S8.3", "Most of what"), c("S8.4")
        s5, whn, twe, oldm, s6 = c("S8.5"), c("S8.5", "When Socrates"), c("S8.5", "Plato was in"), c("S8.5", "David has"), c("S8.6")
        s7, nam, one, shrt, ill, s8, mis = c("S8.7"), c("S8.7", "The names"), c("S8.7", "one by one"), c("S8.7", "Then there's"), c("S8.7", "Plato, if"), c("S8.8"), c("S8.8", "He missed")
        s9, doe, s10, scr, pen, ink = c("S8.9"), c("S8.9", "This doesn't"), c("S8.10"), c("S8.10", "A scroll"), c("S8.10", "A pen"), c("S8.10", "An inkwell")
        s11, mus, s12, yrs, clo, beh = c("S8.11"), c("S8.11", "The museum"), c("S8.12"), c("S8.12", "Maybe this"), c("S8.12", "An old man"), c("S8.12", "and everything")
        s13, clue, xr, hole, abv, pt, s14 = c("S8.13"), c("S8.13", "But there's"), c("S8.13", "An X-ray"), c("S8.13", "a tiny hole"), c("S8.13", "just above"), c("S8.13", "It's the point"), c("S8.14")
        step = (shrt - nam - 1.5) / 4
        return [paint(0, [(0, (.42, .52, .86), 0), (.1, (.27, .58, .50), 3.4), (s3 - .1, P(PHEAD, .26), 2.2), (most, (.25, .58, .42), 4.0), (s4 - .1, (.36, .52, .70), 2.2), (whn - .1, P(PHEAD, .30), 2.4), (oldm - .1, P(PHEAD, .17), 2.0),
                          (s6 - .1, (.27, .56, .44), 2.2), (s8 - .1, P(PHEAD, .24), 2.0), (s9 - .1, (.30, .56, .54), 2.6), (s10 - .1, (.235, .84, .32), 1.8), (scr - .1, (.232, .872, .18), 1.4), (s11 - .1, (.24, .74, .46), 2.4), (mus, (.25, .60, .40), 3.5),
                          (s12 - .1, (.40, .54, .80), 2.8), (clo - .1, (.30, .53, .50), 2.6), (beh, (.46, .52, .92), 4.0)], [
                    SPOT(PLATO, .3, s4 - .2, .55), CH(s2, s3 - .3, "The old man in gray"), CH(s3 + .1, stu - .2, "Plato", serif=True, size=84), CH(stu, wro - .15, "A student of Socrates"), CH(wro, most - .2, "He wrote the book"), CH(most, s4 - .3, "Most of what we know about that day comes from him"),
                    CH(s4, s5 - .3, "So why shouldn't he be here?", serif=True, size=60), CH(s5, whn - .1, "Two reasons"), RING(PHEAD, .046, twe, s6 - .3), CH(twe, oldm - .2, "That day, Plato was in his twenties"), CH(oldm, s6 - .2, "David made him an old man"),
                    CH(s7 + .1, nam - .7, "In his own book, someone asks who was there"), LIST(nam - .1, shrt + .25, "WHO WAS THERE? PLATO'S OWN LIST", [(nam, "Apollodorus"), (nam + step, "Crito and his son Critobulus"), (nam + 2 * step, "Hermogenes, Epigenes, Aeschines"), (nam + 3 * step, "Antisthenes, Ctesippus, Menexenus"), (nam + 4 * step, "and some others")]),
                    CARD(shrt + 1.0, s8 - .4, [RL("THEN ONE SHORT LINE"), RW("“Plato, if I am not mistaken, was ill.”", 88, 34)]),
                    CH(s8, mis - .1, "He told us himself"), CH(mis, s9 - .3, "He missed it", serif=True, size=64), CH(s9, doe - .2, "David knew that book closely"), CH(doe, s10 - .3, "This doesn't look like a mistake"),
                    D.BRIGHT(s10 - .2, s11 - .1, .55, None), CH(s10, scr - .1, "Look at the floor beside him"), RING(SCROLL, .034, scr, s11 - .3, "A scroll", "left"), RING(PEN, .013, pen, s11 - .3, "A pen", "right"), RING(INK, .015, ink, s11 - .3), CH(ink, s11 - .1, "An inkwell"),
                    CH(s11 + .1, mus - .2, "The tools of the man who wrote it down"), CH(mus, s12 - .3, "About the age he was when he told the story"), CH(s12, yrs - .2, "Maybe we are not in the prison at all"), CH(yrs, clo - .2, "Maybe this is years later"),
                    D.MEMORY(clo, s13 - .2), CH(clo + .1, beh - .2, "An old man closes his eyes"), CH(beh, s13 - .3, "Everything behind him is what he sees", serif=True, size=58)]),
                paint(s13 - .25, [(s13 - .25, (.46, .52, .92), 0), (s13, (.38, .52, .78), 3.0), (xr - .1, (.27, .46, .36), 2.0), (hole - .1, (.267, .445, .17), 1.8), (pt - .2, (.45, .50, 1.0), 2.4), (s14 - .1, (.38, .50, .86), 3.0)], [
                    CH(s13 + .1, clue - .2, "We can't prove David meant that"), CH(clue, xr - .2, "But there is one more clue"), CH(xr, hole - .1, "An X-ray found a tiny hole"),
                    D.VANISH(hole, pt, s14, dur + 2), CH(abv, pt - .2, "Just above Plato's head"), CH(pt, s14 - .3, "The point where the room's lines meet"), CH(s14, dur, "The whole room comes out of his head", serif=True, size=60)])]

    def plan9(c, dur):
        """Two letters."""
        two, ld, s2, s3, s4 = c("S9.1", "there are two"), c("S9.1", "L, D"), c("S9.2"), c("S9.3"), c("S9.4")
        s5, rev, dav, man, tru, pri, beg, s6 = c("S9.5"), c("S9.5", "France had"), c("S9.5", "and David was"), c("S9.5", "The man who had paid"), c("S9.5", "Charles-Louis"), c("S9.5", "was in prison"), c("S9.5", "He begged"), c("S9.6")
        s7, gui, s8, s9, spe, ene, rdy, call, wil, s10 = c("S9.7"), c("S9.7", "he went to"), c("S9.8"), c("S9.9"), c("S9.9", "gave a speech"), c("S9.9", "He knew"), c("S9.9", "and he said"), c("S9.9", "And David is said"), c("S9.9", "I will drink"), c("S9.10")
        s11, had, ill, s12 = c("S9.11"), c("S9.11", "David hadn't"), c("S9.11", "He said that"), c("S9.12")
        return [
            paint(0, [(0, (.27, .60, .50), 0), (.1, (.25, .72, .40), 2.4), (two - .2, (.25, .787, .13), 2.0), (s2 - .1, (.25, .775, .17), 2.0), (s3 - .1, (.25, .64, .46), 2.6), (s4 - .1, P(PHEAD, .24), 2.2)], [
                D.BRIGHT(two - .4, s3 + .6, .85), CH(.2, two - .2, "Under him, on the stone"), RING(LD, .017, two + .3, s3 - .4, "L D", "right"), CH(s2, s3 - .2, "Louis David", serif=True, size=64),
                CH(s3, s4 - .2, "His initials, beneath the man who wasn't there"), CH(s4, s5 - .2, "“Neither was I”", serif=True, size=64)]),
            (s5 - .2, "img", CV("tennis_court_oath", (.5, .60, .98), (.5, .55, .62), dav - s5 + 1), [
                FOCUS(s5 + .4, rev - .2, "1794", "Seven years later", 180), CH(rev, dav - .1, "France has had a revolution", y=TOP), CREDIT(rev - .1, dav - .1, "Jacques-Louis David, The Tennis Court Oath, 1791 (Versailles)")]),
            (dav - .1, "img", CB("david_self_1794", man - dav + 1, .31, .80, 8), [
                SIDE(dav, man - .3, [RW("David", 110), RS("One of the powerful men in it", 48, 22)], cx=.68, cy=.45), CREDIT(dav + .1, man - .2, "Self-Portrait, 1794 (Louvre)")]),
            (man - .2, "img", CB("trudaine_suvee", pri - man + 1, .31, .56, 9), [
                SIDE(man, tru - .25, [RS("The man who had paid", 54, 0), RS("for this painting", 54, 10)], cx=.67, cy=.45), SIDE(tru, pri + .1, [RW("Charles-Louis", 88), RW("Trudaine", 88, 8)], cx=.67, cy=.45), CREDIT(man + .2, pri - .1, "Joseph-Benoît Suvée, Charles-Louis Trudaine, 1794 (Tours)")]),
            (pri - .1, "img", CV("saint_lazare_robert", (.5, .72, 1.0), (.42, .74, .74), s7 - pri + 1), [
                CH(pri, beg - .1, "In prison", y=TOP, serif=True, size=60), CH(beg, s7 - .2, "He begged David for help", y=TOP, serif=True, size=60), CREDIT(pri + .1, s7 - .2, "Hubert Robert, Corridor of the Saint-Lazare Prison, about 1794 (Musée Carnavalet)")]),
            (s7 - .1, "img", CV("roll_call_muller", (.5, .5, 1.0), (.52, .48, .62), s8 - s7 + 1), [
                FOCUS(s7 + .4, gui - .2, "July 26, 1794", "Charles-Louis Trudaine", 150), CH(gui, s8 - .2, "The guillotine", y=TOP, serif=True, size=64), CREDIT(gui - .1, s8 - .2, "Charles Louis Müller, Roll Call of the Last Victims of the Terror, 1850 (Art Institute of Chicago)")]),
            paint(s8 - .2, [(s8 - .2, (.30, .52, .42), 0), (s8, P(PHEAD, .22), 3.6)], [CH(s8, s9 - .3, "This time, David was the one looking away", serif=True, size=58)]),
            (s9 - .2, "img", CB("robespierre", spe - s9 + 1, .31, .80, 11), [
                SIDE(s9, spe - .1, [RS("That same night", 50, 0), RW("Robespierre", 104, 28), RS("David's friend", 50, 20)], cx=.68, cy=.45), CREDIT(s9 + .1, spe - .1, "Unknown artist, Robespierre, about 1790 (Musée Carnavalet)")]),
            (spe - .1, "img", E.K.cover_keys("jacobins_8_thermidor", [(spe - .1, (.5, .52, .98), 0), (ene - .2, (.27, .33, .50), 2.4), (rdy, (.26, .32, .42), 4.0), (call - .1, (.64, .48, .50), 1.8), (wil, (.64, .46, .42), 4.0)]), [
                CH(ene, rdy - .15, "His enemies are closing in", y=TOP), CH(rdy, call - .2, "“Ready to drink the hemlock”", y=TOP, serif=True, size=60), CREDIT(spe + .1, call - .2, "Auguste Raffet, Robespierre at the Jacobin Club, 1834 (Musée Carnavalet)"),
                CARD(call + 1.1, s10 - .55, [RL("DAVID IS SAID TO HAVE CALLED OUT"), RW("“I will drink it with you.”", 100, 34)]), CH(s10, s11 + .3, "Did he?", y=TOP, serif=True, size=72)]),
            (s11 + .35, "img", CV("robespierre_execution", (.5, .5, .98), (.70, .36, .52), had - s11 + 1), [
                CH(s11, had - .1, "Two days later, Robespierre was dead", y=TOP), CREDIT(s11 + .4, had - .1, "Unknown artist, Execution of Robespierre, 1794 (BnF)")]),
            (had - .1, "img", CV("robespierre_arrest", (.5, .5, .98), (.60, .48, .60), ill - had + 1), [
                CH(had, ill - .1, "David hadn't been there when he fell", y=TOP), CREDIT(had, ill - .1, "J.-J.-F. Tassaert after Harriet, Arrest of Robespierre, about 1794 (Musée Carnavalet)")]),
            (ill - .1, "img", CV("david_self_1794", (.5, .30, .95), (.5, .28, .66), s12 - ill + 1), [CH(ill, s12 - .2, "He said that he was ill", y=E.H - s(245), serif=True, size=64), CREDIT(ill, s12 - .2, "Jacques-Louis David, Self-Portrait, 1794 (Louvre)")]),
            paint(s12 - .2, [(s12 - .2, P(PHEAD, .30), 0), (s12, P(PHEAD, .22), 3.0)], [CH(s12, dur + 1, "Just like Plato", serif=True, size=72)])]

    def plan10(c, dur):
        """The question."""
        hd, cup, fri, s2, s3, was = c("S10.1", "The hand"), c("S10.1", "The cup"), c("S10.1", "The friend"), c("S10.2"), c("S10.3"), c("S10.3", "Was he right")
        return [paint(0, [(0, WIDE, 0), (.1, (.5, .5, .92), 4.0), (hd - .2, (.51, .43, .24), 1.2), (cup - .1, (.525, .46, .17), 1.2), (fri - .2, (.73, .52, .40), 1.4), (s2 - .1, (.26, .56, .42), 1.8), (s3 - .1, (.56, .47, .74), 2.6), (was - .1, (.60, .42, .50), 3.0), (dur - .2, WIDE, 4.0)], [
            CH(.2, hd - .3, "Look at it one more time"), CH(fri + .1, s2 - .3, "The friend who wanted to save him"), CH(s2, s3 - .3, "The old man who has to live with it"),
            CH(s3, was - .2, "He could have walked out of that room"), CH(was, dur + .6, "Was he right to stay?", serif=True, size=72)])]

    return {1: plan1, 2: plan2, 3: plan3, 4: plan4, 5: plan5, 6: plan6, 7: plan7, 8: plan8, 9: plan9, 10: plan10}
