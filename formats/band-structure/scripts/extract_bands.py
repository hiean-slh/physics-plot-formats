"""Extract electronic path bands from VASP band directories.

Usage:
  python extract_bands.py --root /path/to/mBJ --pressures 0G 1.5G 3G --out work/bands_raw.json

Each <root>/<pressure>/band/ must contain EIGENVAL, KPOINTS, POSCAR or CONTCAR.
The KPOINTS first line is a mixed mesh+path line: n_irr at field 4 (0-based),
so EIGENVAL[:n_irr] is the irreducible mesh and EIGENVAL[n_irr:n_irr+n_path] the path.
"""
import argparse
import json
import math
import os

import numpy as np


def _floats(tokens):
    out = []
    for t in tokens:
        try:
            out.append(float(t))
        except ValueError:
            break
    return out


def read_poscar(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = [l.rstrip("\n") for l in f]
    s = float(lines[1].split()[0])
    a = np.array([[float(x) for x in lines[i].split()[:3]] for i in (2, 3, 4)]) * s
    return a


def recip(a):
    v = float(np.dot(a[0], np.cross(a[1], a[2])))
    b = np.zeros((3, 3))
    for i in range(3):
        j, k = (i + 1) % 3, (i + 2) % 3
        b[i] = 2.0 * math.pi * np.cross(a[j], a[k]) / v
    return b


def read_kpoints(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        first = f.readline()
    vals = _floats(first.split())
    n_irr = int(round(vals[4]))
    n_path = int(round(vals[6]))
    nseg = int(round(vals[7]))
    seg = [int(round(v)) for v in vals[8:8 + nseg]]
    return n_irr, n_path, seg


def read_eigenval(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    lines = text.split("\n")
    nelect, nk, nb = (int(float(x)) for x in lines[5].split()[:3])
    idx = 6
    ks = np.zeros((nk, 3))
    e = np.zeros((nk, nb))
    for ik in range(nk):
        while idx < len(lines) and not lines[idx].strip():
            idx += 1
        ks[ik] = [float(x) for x in lines[idx].split()[:3]]
        idx += 1
        for ib in range(nb):
            e[ik, ib] = float(lines[idx].split()[1])
            idx += 1
    return nelect, nk, nb, ks, e


def path_x(kfrac, b, seg, collapse_jumps=True):
    x = [0.0]
    starts = np.cumsum([0] + seg[:-1])
    for i in range(1, len(kfrac)):
        d = float(np.linalg.norm(np.dot(kfrac[i] - kfrac[i - 1], b)))
        if collapse_jumps and i in set(int(s) for s in starts[1:]):
            d = 0.0
        x.append(x[-1] + d)
    return x


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--pressures", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--band-dir", default="band")
    args = ap.parse_args()

    out = {}
    for p in args.pressures:
        d = os.path.join(args.root, p, args.band_dir)
        pos = os.path.join(d, "CONTCAR") if os.path.exists(os.path.join(d, "CONTCAR")) else os.path.join(d, "POSCAR")
        n_irr, n_path, seg = read_kpoints(os.path.join(d, "KPOINTS"))
        nelect, nk, nb, ks, e = read_eigenval(os.path.join(d, "EIGENVAL"))
        if n_irr + n_path != nk:
            raise SystemExit("%s: n_irr+n_path=%d != NKPTS=%d" % (p, n_irr + n_path, nk))
        nocc = nelect // 2
        kp = ks[n_irr:n_irr + n_path]
        ep = e[n_irr:n_irr + n_path]
        vbm = float(e[:, :nocc].max())
        cbm = float(e[:, nocc:].min())
        pvbm = float(ep[:, :nocc].max())
        pcbm = float(ep[:, nocc:].min())
        b = recip(read_poscar(pos))
        starts = [int(s) for s in np.cumsum([0] + seg[:-1])]
        out[p] = {
            "n_irr": n_irr,
            "n_path": n_path,
            "seg_pts": seg,
            "seg_starts": starts,
            "nelect": nelect,
            "nocc": nocc,
            "nk": nk,
            "nb": nb,
            "vbm": round(vbm, 4),
            "cbm_all": round(cbm, 4),
            "gap_all": round(cbm - vbm, 4),
            "vbm_path": round(pvbm, 4),
            "cbm_path": round(pcbm, 4),
            "gap": round(pcbm - pvbm, 4),
            "x_path": [round(v, 5) for v in path_x(kp, b, seg)],
            "kfrac": [[round(float(v), 6) for v in row] for row in kp],
            "bands": [[round(float(v), 4) for v in row] for row in ep.T],
        }
        print("%-6s nk=%4d nb=%2d n_irr=%4d n_path=%3d gap=%.3f eV" % (p, nk, nb, n_irr, n_path, pcbm - pvbm))

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
