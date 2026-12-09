"""Verify an exported band figure: PDF font names and PNG frame thickness / inward ticks.

Usage: python verify_output.py --png fig/band_0_GPa.png --pdf fig/band_0_GPa.pdf
"""
import argparse

import numpy as np
from PIL import Image


def check_pdf_fonts(path):
    import pymupdf
    doc = pymupdf.open(path)
    names = set()
    for page in doc:
        for f in page.get_fonts(full=True):
            names.add(f[3])
    bad = [n for n in names if "Times" not in n]
    return sorted(names), bad


def frame_scan(png):
    im = np.array(Image.open(png).convert("L"))
    dark = im < 128
    h, w = dark.shape
    row = dark[h // 2]
    col = dark[:, w // 2]
    def edges(vec):
        idx = np.where(vec)[0]
        return (int(idx[0]), int(idx[-1])) if len(idx) else (None, None)
    left, right = edges(row)
    top, bottom = edges(col)
    def thickness(vec, i, step):
        n = 0
        while 0 <= i < len(vec) and vec[i]:
            n += 1
            i += step
        return n
    return {
        "left_px": thickness(row, left, 1),
        "right_px": thickness(row, right, -1),
        "top_px": thickness(col, top, 1),
        "bottom_px": thickness(col, bottom, -1),
        "bbox": (left, right, top, bottom),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", required=True)
    ap.add_argument("--pdf")
    args = ap.parse_args()

    info = frame_scan(args.png)
    print("frame", info)
    w = info["bbox"][1] - info["bbox"][0]
    print("plot width px", w)
    if args.pdf:
        names, bad = check_pdf_fonts(args.pdf)
        print("pdf fonts", names)
        print("NON-Times fonts:", bad if bad else "none")


if __name__ == "__main__":
    main()
