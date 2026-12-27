import sys; sys.argv = [sys.argv[0], "640"]
import chapters as C
for ch in range(12):
    p = C.plan(ch)
    # other text overlays: how long each is readable inside its own shot
    shots = p["shots"]
    for i, (start, _, _, ovs) in enumerate(shots):
        end = shots[i + 1][0] if i + 1 < len(shots) else p["dur"]
        for o in ovs:
            if isinstance(o, C.Timed) or not getattr(o, "__closure__", None):
                continue
            v = dict(zip(o.__code__.co_freevars, [c.cell_contents for c in o.__closure__]))
            q = o.__qualname__.split(".")[0]
            t0, t1 = v.get("t0"), v.get("t1", v.get("t_out"))
            if "items" in v:                                    # ROW
                last = v["items"][-1][0]; vis = min(t1, end) - last - .45
                if vis < 1.45: print("ROW ", ch, v["items"][-1][1], round(vis, 2))
            elif "rows" in v and q == "LIST":
                last = v["rows"][-1][0]; vis = min(t1, end) - last - .5
                if vis < 1.45: print("LIST", ch, v["rows"][-1][1], round(vis, 2))
            elif t0 is not None and t1 is not None:
                vis = min(t1, end) - max(t0, start) - .55
                if vis < 1.45: print(q, ch, round(t0, 1), round(vis, 2), str(v.get("label") or v.get("rows") or v.get("big") or "")[:80])
print("moved or short:")
for x in C.FITLOG:
    print("  ", x)
