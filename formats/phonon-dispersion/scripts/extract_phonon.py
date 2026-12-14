"""Normalise phonon dispersion output into a plot payload.

Supported inputs (auto-detected):
  1. phonopy band.yaml      -- {"segment_nqpoint":[..], "phonon":[{"distance":d,"band":[{"frequency":f},..]},..]}
  2. phonopy band.dat       -- one block per segment, blank line between, col0 = distance, rest = freqs
  3. wide CSV/whitespace    -- col0 = path coordinate, remaining columns = frequencies

Output payload:
  {"unit":"THz","x":[..],"nodes":[[idx,"Γ"],..],"freqs":{"label":[[..],..]},"meta":{..}}

Usage:
  python extract_phonon.py --input band.yaml --out payload.json --unit THZ \
      --labels G M K G A L --series 0GPa
"""
import argparse
import json
import re
import sys

GREEK = {"G": "\u0393", "GAMMA": "\u0393", "SIGMA": "\u03a3"}


def norm_label(s):
    return GREEK.get(s.upper(), s)


def read_band_yaml(path):
    try:
        import yaml
    except ImportError:
        sys.exit("band.yaml needs PyYAML: pip install pyyaml")
    d = yaml.safe_load(open(path, encoding="utf-8"))
    seg = d.get("segment_nqpoint") or []
    phon = d["phonon"]
    x, freqs, nodes = [], [], []
    total = 0
    for k, s in enumerate(seg):
        nodes.append([total, None])
        total += int(s)
    for p in phon:
        x.append(float(p["distance"]))
        freqs.append([float(b["frequency"]) for b in p["band"]])
    return x, freqs, nodes


def read_bench_dat(path):
    blocks, cur = [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        t = line.strip()
        if not t:
            if cur:
                blocks.append(cur)
                cur = []
            continue
        if t.startswith("#"):
            continue
        cur.append([float(v) for v in t.split()])
    if cur:
        blocks.append(cur)
    x, freqs, nodes = [], [], []
    idx = 0
    for b in blocks:
        nodes.append([idx, None])
        for row in b:
            x.append(row[0])
            freqs.append(row[1:])
            idx += 1
    return x, freqs, nodes


def read_wide(path):
    x, freqs = [], []
    for line in open(path, encoding="utf-8", errors="replace"):
        t = line.strip()
        if not t or t.startswith("#"):
            continue
        row = [float(v) for v in re.split(r"[,\s]+", t) if v]
        x.append(row[0])
        freqs.append(row[1:])
    return x, freqs, [[0, None]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--unit", default="THZ", choices=["THZ", "MEV"])
    ap.add_argument("--labels", nargs="*", default=None)
    ap.add_argument("--series", default="series")
    ap.add_argument("--natoms", type=int, default=None)
    a = ap.parse_args()

    low = a.input.lower()
    if low.endswith((".yaml", ".yml")):
        x, freqs, nodes = read_band_yaml(a.input)
    elif low.endswith(".dat"):
        x, freqs, nodes = read_bench_dat(a.input)
    else:
        x, freqs, nodes = read_wide(a.input)

    labels = [norm_label(s) for s in (a.labels or [])]
    for i, n in enumerate(nodes):
        n[1] = labels[i] if i < len(labels) else ""

    nb = len(freqs[0])
    payload = {
        "unit": a.unit,
        "x": [round(v, 6) for v in x],
        "nodes": nodes,
        "freqs": {a.series: [[round(v, 4) for v in row] for row in freqs]},
        "meta": {"nbranch": nb, "nq": len(x), "natoms": a.natoms or nb // 3, "source": a.input},
    }
    json.dump(payload, open(a.out, "w", encoding="utf-8"), ensure_ascii=False)
    print("wrote", a.out, "nbranch", nb, "nq", len(x), "nodes", len(nodes))


if __name__ == "__main__":
    main()
