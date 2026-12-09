"""Build the Origin plotting payload: equal-segment x axis, NaN-free flat bands.

Input : bands_raw.json  (from extract_bands.py)
Output: plot9seg.json   {x, panels{name: flat y}, info{name: {gap, nband}}}
"""
import argparse
import json

PER = 100  # samples per path segment


def flat_band(vals, seg_pts, per=PER):
    out = []
    start = 0
    for npts in seg_pts:
        seg = vals[start:start + npts]
        start += npts
        if len(seg) < 2:
            seg = list(seg) * 2
        for i in range(per):
            t = i / per * (len(seg) - 1)
            i0 = int(t)
            i1 = min(i0 + 1, len(seg) - 1)
            out.append(seg[i0] + (seg[i1] - seg[i0]) * (t - i0))
    out.append(vals[-1])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--window", type=float, default=3.0)
    args = ap.parse_args()

    with open(args.inp, encoding="utf-8") as f:
        raw = json.load(f)

    per_band = 9 * PER + 1
    panels = {}
    info = {}
    for name, d in raw.items():
        vbm = d["vbm"]
        rel = [[v - vbm for v in band] for band in d["bands"]]
        keep = [b for b in rel if min(b) <= args.window and max(b) >= -args.window]
        if not keep:
            continue
        flat = []
        for b in keep:
            flat.extend(flat_band(b, d["seg_pts"]))
        assert len(flat) == per_band * len(keep), "%s: %d != %d" % (name, len(flat), per_band * len(keep))
        panels[name] = [round(v, 4) for v in flat]
        info[name] = {"gap": d["gap"], "nband": len(keep), "vbm": vbm}

    payload = {
        "x": [round(i / PER, 4) for i in range(per_band)],
        "panels": panels,
        "info": info,
        "ticks": list(range(10)),
        "tick_labels": ["\u0393", "M", "K", "\u0393", "A", "L", "H", "A|L", "M|H", "K"],
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    print("wrote", args.out, {k: v["nband"] for k, v in info.items()})


if __name__ == "__main__":
    main()
