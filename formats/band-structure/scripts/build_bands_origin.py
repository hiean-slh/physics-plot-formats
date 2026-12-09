"""Drive Origin (via origin-mcp) to produce band figures from plot9seg.json.

Validated on the 2026-12 Mg3Sb2 mBJ dataset (6 pressures, 9-segment path).
Requires: Origin running, origin-mcp server reachable, style.json + payload.

Usage:
  python build_bands_origin.py --payload plot9seg.json --style ../../formats/band-structure/style.json \
      --outdir fig --opju fig/bands.opju
"""
import argparse
import json
import os
import sys

import win32com.client as w

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp_client import MCP  # noqa: E402


def page(app, name):
    for j in range(app.GraphPages.Count):
        pp = app.GraphPages.Item(j)
        if pp.Name == name:
            return pp
    return None


def text_objects(gp):
    objs = gp.Layers(0).GraphObjects
    out = []
    for j in range(objs.Count):
        o = objs.Item(j)
        nm = str(o.Name)
        if nm == "Text":
            out.append((0, o))
        elif nm.startswith("Text") and nm[4:].isdigit():
            out.append((int(nm[4:]), o))
    out.sort(key=lambda t: t[0])
    return [o for _, o in out]


def set_fonts(app, g, idx):
    gp = page(app, g)
    if gp is None:
        return 0
    n = 0
    for li in range(gp.Layers.Count):
        objs = gp.Layers(li).GraphObjects
        for j in range(objs.Count):
            o = objs.Item(j)
            try:
                if str(o.Name) in ("__FRAMESRCDATAINFOS", "__BCO2", "_202"):
                    continue
                o.SetNumProp("font", idx)
                n += 1
            except Exception:
                pass
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--style", required=True)
    ap.add_argument("--outdir", default="fig")
    ap.add_argument("--opju", default=None)
    ap.add_argument("--pressures", nargs="*", default=None)
    args = ap.parse_args()

    pl = json.load(open(args.payload, encoding="utf-8"))
    st = json.load(open(args.style, encoding="utf-8"))
    x = pl["x"]
    names = args.pressures or list(pl["panels"].keys())
    letters = st["panel_label"]["letters"]
    labels = pl.get("tick_labels", st["path"]["labels"])
    xs = [0.36, 1, 2, 3, 4, 5, 6, 7, 8, 8.84]
    font_idx = float(st["font"]["origin_index"])
    pt = st["font_pt"]
    line = st["line"]
    axes = st["axes"]
    os.makedirs(args.outdir, exist_ok=True)

    m = MCP()

    def C(name, a):
        try:
            return json.loads(m.call(name, a))
        except Exception:
            return {"raw": ""}

    app = w.Dispatch("Origin.ApplicationSI")
    made = []
    for i, P in enumerate(names):
        flat = pl["panels"][P]
        nband = pl["info"][P]["nband"]
        per = len(flat) // nband
        cols = {"k": x}
        for j in range(nband):
            cols["E%d" % (j + 1)] = flat[j * per:(j + 1) * per]
        ws = C("origin_write_data", {"columns": cols})["worksheet"]
        g = C("origin_plot", {"worksheet": ws, "plot_type": "line"})["graph"]
        C("origin_edit_page", {"graph": g, "page_size_cm": st["page_cm"]})
        C("origin_edit_page", {"graph": g, "layer": 0, "layer_geometry_pct": st["layer_pct"]})
        C("origin_edit_plot", {"graph": g, "edits": [{"layer": 0, "plot": j,
                                                      "color": line["color"],
                                                      "line_width_pt": line["width_pt"]}
                                                     for j in range(nband)]})
        C("origin_edit_axis", {"graph": g, "axis": "x",
                               "from_value": axes["x"]["from"], "to_value": axes["x"]["to"], "title": " ",
                               "props": {"major_increment": axes["x"]["increment"], "tick_length": st["tick"]["length_pt"],
                                         "label_font_pt": 1, "show_grids": 1, "grid_major_type": st["grid"]["major_type"],
                                         "minor_ticks": 0, "show_axes": 3}})
        C("origin_edit_axis", {"graph": g, "axis": "y",
                               "from_value": axes["y"]["from"], "to_value": axes["y"]["to"], "title": axes["y"]["title"],
                               "props": {"major_increment": axes["y"]["increment"], "tick_length": st["tick"]["length_pt"],
                                         "label_font_pt": pt["tick"], "show_grids": 0, "grid_major_type": 1,
                                         "minor_ticks": 0, "show_axes": 3}})
        th = st["spine_pt"]
        tk = st["tick"]["mask"]
        m.call("origin_labtalk", {"script": (
            "win -a %s; layer -s 1; legend.show=0; "
            "layer.x.thickness=%s; layer.y.thickness=%s; layer.x2.thickness=%s; layer.y2.thickness=%s; "
            "layer.x.ticks=%s; layer.y.ticks=%s; layer.x2.ticks=%s; layer.y2.ticks=%s;") % (g, th, th, th, th, tk, tk, tk, tk)})
        m.call("origin_labtalk", {"script": (
            "win -a %s; layer -s 1; yl.fsize=%d; "
            "layer.x.label.font=%d; layer.y.label.font=%d; layer.x2.label.font=%d; layer.y2.label.font=%d;")
            % (g, pt["axis_title"], font_idx, font_idx, font_idx, font_idx)})

        C("origin_annotate", {"graph": g, "items": [{"text": t, "x": xs[j], "y": st["path"]["label_y"],
                                                     "size": pt["node_label"]}
                                                    for j, t in enumerate(labels)]})
        C("origin_annotate", {"graph": g, "items": [{"text": st["panel_label"]["template"] % (letters[i], P),
                                                     "x": st["panel_label"]["x"], "y": st["panel_label"]["y"],
                                                     "size": pt["panel_label"]}]})
        eg = pl["info"][P]["gap"]
        C("origin_annotate", {"graph": g, "items": [{"text": "%.2f eV" % eg,
                                                     "x": st["gap_label"]["x"], "y": eg / 2.0,
                                                     "size": pt["gap_value"]}]})
        set_fonts(app, g, font_idx)

        # annotate size is ignored by Origin: enforce fsize per object, then re-centre
        gp = page(app, g)
        texts = text_objects(gp)
        sizes = [pt["node_label"]] * len(labels) + [pt["panel_label"], pt["gap_value"]]
        for k, o in enumerate(texts):
            try:
                o.SetNumProp("fsize", float(sizes[k] if k < len(sizes) else pt["node_label"]))
            except Exception:
                pass
        for k, o in enumerate(texts[:len(labels)]):
            try:
                dx = o.GetNumProp("dx")
                c = max(dx / 2.0 + 0.02, min(axes["x"]["to"] - dx / 2.0 - 0.02, xs[k]))
                o.SetNumProp("x1", c - dx / 2.0)
            except Exception:
                pass
        for o in texts[len(labels):len(labels) + 1]:
            try:
                o.SetNumProp("x1", st["gap_label"]["x"] - 0.51)
                o.SetNumProp("y1", eg / 2.0 + 0.235)
            except Exception:
                pass

        tag = P.replace(" ", "_")
        C("origin_export", {"graph": g, "file_path": os.path.join(args.outdir, "band_%s.png" % tag),
                            "format": "png", "width": st["export"]["png_width_px"]})
        C("origin_export", {"graph": g, "file_path": os.path.join(args.outdir, "band_%s.pdf" % tag), "format": "pdf"})
        made.append({"pressure": P, "graph": g, "worksheet": ws, "gap": round(eg, 4), "nband": nband})
        print("%-8s %-8s nb=%d gap=%.3f" % (P, g, nband, eg))

    if args.opju:
        print(str(C("origin_save_project", {"path": args.opju}))[:80],
              os.path.getsize(args.opju), "bytes")
    m.close()
    with open(os.path.join(args.outdir, "made.json"), "w", encoding="utf-8") as f:
        json.dump(made, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
