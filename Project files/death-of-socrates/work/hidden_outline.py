"""Our own outline of the painted-over woman and child (NOT the Met's scan). On screen it must say
"our illustration, not the real scan" (rulebook 6.6). Position follows the Met's published description and map.
Points are in a 840x1400 view of full-size box x540-960, y860-1560 (scale 2). Run: python hidden_outline.py [PREVIEW.jpg]"""
import os, sys, json
from PIL import Image, ImageDraw, ImageFilter
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WOMAN = [
 [(262,262),(266,245),(283,233),(305,236),(322,254),(331,285),(338,312)],                       # veil over the head
 [(347,372),(366,420),(380,470),(390,526)],                                                    # cloak, back
 [(262,262),(258,272),(252,283),(258,288),(257,297),(266,306),(276,309)],                       # face
 [(276,240),(287,262),(289,290),(280,312),(262,334),(238,362),(204,386),(166,404)],             # veil edge, front of cloak
 [(296,338),(287,372),(262,408),(232,440)], [(312,350),(308,405),(296,474)], [(330,372),(338,430),(345,502)]]  # folds
CHILD = [
 [(352,284),(343,268),(349,250),(367,243),(384,250),(390,264),(396,273),(389,278),(388,287),(376,293),(362,292)],  # head, looking back
 [(352,262),(362,256),(374,258),(384,252)],                                                    # hair
 [(356,294),(332,304),(306,308),(290,314)], [(352,308),(330,317),(306,319),(290,314)],          # arm round her neck
 [(380,293),(398,302),(422,304),(440,296),(452,288)], [(386,314),(404,317),(426,315),(442,306),(456,298)],  # arm reaching back
 [(452,288),(462,281)], [(454,292),(467,288)], [(456,298),(468,296)],                          # fingers
 [(386,314),(390,340),(382,364),(362,382),(347,372),(342,345),(348,316)]]                      # body
def spline(p, n=14):
    q = [p[0]] + p + [p[-1]]; o = []
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        for k in range(n):
            t = k / n; o.append(tuple(.5*(2*b[i]+(c[i]-a[i])*t+(2*a[i]-5*b[i]+4*c[i]-d[i])*t*t+(3*b[i]-a[i]-3*c[i]+d[i])*t**3) for i in (0, 1)))
    return o + [p[-1]]
K = 4
def layer(groups, w):
    im = Image.new("L", (840*K//2, 1400*K//2)); d = ImageDraw.Draw(im); s = K/2
    for g in groups:
        for st in g:
            pts = [(x*s, y*s) for x, y in spline(st)]; d.line(pts, fill=255, width=int(w*s), joint="curve")
            for x, y in (pts[0], pts[-1]): d.ellipse((x-w*s/2, y-w*s/2, x+w*s/2, y+w*s/2), fill=255)
    return im
def rgba(groups):
    L = layer(groups, 3.2); glow = L.filter(ImageFilter.GaussianBlur(12)).point(lambda v: min(255, int(v*1.1)))
    o = Image.new("RGBA", L.size, (255, 196, 110, 0)); o.putalpha(glow)
    t = Image.new("RGBA", L.size, (255, 240, 214, 0)); t.putalpha(L); return Image.alpha_composite(o, t)
if __name__ == "__main__":
    for n, g in (("hidden_both", (WOMAN, CHILD)), ("hidden_woman", (WOMAN,)), ("hidden_child", (CHILD,))): rgba(g).save(f"{H}/assets/drawn/{n}.png")
    json.dump({"box_in_socrates_full": [540, 860, 960, 1560], "note": "PNG covers exactly this box at 4x; label it 'our illustration, not the real scan'",
               "woman": WOMAN, "child": CHILD}, open(f"{H}/assets/drawn/hidden.json", "w"))
    if len(sys.argv) > 1:
        b = Image.open(f"{H}/assets/painting/socrates_full.jpg").crop((540, 860, 960, 1560)).resize((1680, 2800)).point(lambda v: int(v*.75)).convert("RGBA")
        Image.alpha_composite(b, rgba((WOMAN, CHILD))).convert("RGB").crop((150, 150, 1450, 1250)).save(sys.argv[1])
