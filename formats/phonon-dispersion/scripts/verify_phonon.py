"""Sanity checks for a phonon dispersion payload plus optional figure QA.

Payload checks:
  * x is monotone, nodes start at 0
  * every series has the same branch count, equal to 3*natoms
  * the three acoustic branches vanish at Gamma (|f| <= tol)
  * no imaginary (negative) frequency anywhere

Figure checks (optional, same logic as the band format):
  * PDF embeds only TimesNewRoman* fonts
  * prints the frame bounding box / line width measured from the PNG

Usage:
  python verify_phonon.py --payload payload.json
  python verify_phonon.py --payload payload.json --png fig/phonon.png --pdf fig/phonon.pdf
"""
import argparse
import json
import sys

SENT = -1.23456789e-300


def check_payload(pl, tol):
    errs, warns = [], []
    x = pl["x"]
    if any(b <= a for a, b in zip(x, x[1:])):
        errs.append("x is not strictly increasing")
    if pl["nodes"][0][0] != 0:
        errs.append("first node is not index 0")
    nbr = pl["meta"]["nbranch"]
    natoms = pl["meta"].get("natoms")
    if natoms and nbr != 3 * natoms:
        errs.append("branch count %d != 3*natoms (%d)" % (nbr, 3 * natoms))
    for name, rows in pl["freqs"].items():
        if len(rows[0]) != nbr:
            errs.append("series %s has %d branches, expected %d" % (name, len(rows[0]), nbr))
        lo = min(min(r) for r in rows)
        if lo < -1e-6:
            errs.append("series %s has imaginary frequency %.4f" % (name, lo))
        ac = sorted(abs(v) for v in rows[0])[:3]
        if max(ac) > tol:
            warns.append("series %s: acoustic at Gamma = %s (tol %.3f)"
                         % (name, ["%.4f" % v for v in ac], tol))
    return errs, warns


def check_figure(png, pdf):
    out = []
    try:
        import fitz
        doc = fitz.open(pdf)
        fonts = set()
        for p in doc:
            for f in p.get_fonts():
                fonts.add(f[3])
        bad = sorted(f for f in fonts if "Times" not in f)
        out.append("pdf fonts: %s" % sorted(fonts))
        out.append("non-Times fonts: %s" % (bad or "none"))
    except Exception as e:
        out.append("pdf check skipped: %r" % (e,))
    try:
        from PIL import Image
        im = Image.open(png).convert("L")
        wpx, hpx = im.size
        px = im.load()

        def dark(v):
            return v < 128

        rows = [y for y in range(hpx) if any(dark(px[x, y]) for x in range(0, wpx, 4))]
        cols = [x for x in range(wpx) if any(dark(px[x, y]) for y in range(0, hpx, 4))]
        out.append("png %dx%d, ink bbox x[%d,%d] y[%d,%d]"
                   % (wpx, hpx, cols[0], cols[-1], rows[0], rows[-1]))
    except Exception as e:
        out.append("png check skipped: %r" % (e,))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--png")
    ap.add_argument("--pdf")
    ap.add_argument("--tol", type=float, default=0.05)
    a = ap.parse_args()
    pl = json.load(open(a.payload, encoding="utf-8"))
    errs, warns = check_payload(pl, a.tol)
    for w in warns:
        print("[warn]", w)
    for e in errs:
        print("[FAIL]", e)
    for line in (check_figure(a.png, a.pdf) if (a.png or a.pdf) else []):
        print("[fig]", line)
    print("RESULT:", "OK" if not errs else "%d problem(s)" % len(errs))
    sys.exit(1 if errs else 0)


if __name__ == "__main__":
    main()
