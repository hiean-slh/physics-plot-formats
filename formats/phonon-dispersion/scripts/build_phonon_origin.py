"""Drive Origin (via origin-mcp) to draw phonon dispersion from a payload.

Payload: extract_phonon.py output (unit THz or MEV, one or more series).
Style  : ../style.json

Usage:
  python build_phonon_origin.py --payload payload.json --style ../style.json \
      --outdir fig --opju fig/phonon.opju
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


def object_list(gp):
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


def normalise_x(x, nodes):
    """Map raw path coordinate to 0..N-1 so every segment is one unit wide."""
    idx = [n[0] for n in nodes]
    idx[-1] = min(idx[-1], len(x) - 1)
    out = []
    for i, v in enumerate(x):
        for s in range(len(idx) - 1):
            a, b = idx[s], idx[s + 1]
            if a <= i <= b and b > a:
                out.append(s + (i - a) / float(b - a))
                break
        else:
            out.append(float(len(nodes) - 1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--style", required=True)
    ap.add_argument("--outdir", default="fig")
    ap.add_argument("--opju", default=None)
    args = ap.parse_args()

    pl = json.load(open(args.payload, encoding="utf-8"))
    st = json.load(open(args.style, encoding="utf-8"))
    os.makedirs(args.outdir, exist_ok=True)

    xs = normalise_x(pl["x"], pl["nodes"])
    names = list(pl["freqs"].keys())
    compare = len(names) > 1
    series_style = st["series_compare"] if compare else [st["series_single"]]
    nbr = pl["meta"]["nbranch"]
    nodes = pl["nodes"]
    fp = st["font_pt"]
    font_idx = float(st["font"]["origin_index"])

    m = MCP()

    def C(tool, payload):
        try:
            return json.loads(m.call(tool, payload))
        except Exception:
            return {}

    cols = {"q": xs}
    for k, nm in enumerate(names):
        rows = pl["freqs"][nm]
        for j in range(nbr):
            cols["f%d_%d" % (k, j)] = [row[j] if j < len(row) else None for row in rows]
    info = C("origin_write_data", {"columns": cols})
    ws = info["worksheet"]
    graph = C("origin_plot", {"worksheet": ws, "plot_type": "line"})["graph"]

    C("origin_edit_page", {"graph": graph, "page_size_cm": st["page_cm"]})
    C("origin_edit_page", {"graph": graph, "layer": 0, "layer_geometry_pct": st["layer_pct"]})

    edits = []
    for k in range(len(names)):
        s = series_style[min(k, len(series_style) - 1)]
        for j in range(nbr):
            edits.append({"layer": 0, "plot": k * nbr + j, "color": s["color"],
                          "line_width_pt": s["width_pt"], "line_style": s.get("style", 0)})
    C("origin_edit_plot", {"graph": graph, "edits": edits})

    y = st["axes"]["y"]
    C("origin_edit_axis", {"graph": graph, "axis": "x",
                           "from_value": -0.02, "to_value": len(nodes) - 1 + 0.02, "title": " ",
                           "props": {"major_increment": st["axes"]["x"]["increment"],
                                     "tick_length": st["tick"]["length_pt"], "label_font_pt": 1,
                                     "show_grids": 1, "grid_major_type": st["grid"]["major_type"],
                                     "minor_ticks": 0, "show_axes": 3}})
    C("origin_edit_axis", {"graph": graph, "axis": "y",
                           "from_value": y["from"], "to_value": y["to"], "title": y["title"],
                           "props": {"major_increment": y["increment"],
                                     "tick_length": st["tick"]["length_pt"],
                                     "label_font_pt": fp["tick"], "show_grids": 0,
                                     "grid_major_type": 1, "minor_ticks": 0, "show_axes": 3}})

    th, tk = st["spine_pt"], st["tick"]["mask"]
    m.call("origin_labtalk", {"script": (
        "win -a %s; layer -s 1; "
        "layer.x.thickness=%s; layer.y.thickness=%s; layer.x2.thickness=%s; layer.y2.thickness=%s; "
        "layer.x.ticks=%s; layer.y.ticks=%s; layer.x2.ticks=%s; layer.y2.ticks=%s; "
        "layer.x.label.font=%d; layer.y.label.font=%d; layer.x2.label.font=%d; layer.y2.label.font=%d; "
        "yl.fsize=%d; yl.font=%d; xb.font=%d;")
        % (graph, th, th, th, th, tk, tk, tk, tk, font_idx, font_idx, font_idx, font_idx,
           fp["axis_title"], font_idx, font_idx)})

    # Labels go BELOW the frame in layer-percent coordinates: data-space labels outside the
    # axis range get clamped by Origin (the first one snaps to the layer centre).
    lab = [n[1] for n in nodes]
    yl = 100.0 + 4.0
    script = "win -a %s; layer -s 1;" % graph
    for s, t in enumerate(lab):
        if not t:
            continue
        px = 100.0 * s / float(len(lab) - 1)
        script += ' label -p %.4f %.1f "%s"; text.fsize=%d; text.font=%d;' % (
            px, yl, t, fp["node_label"], font_idx)
    m.call("origin_labtalk", {"script": script})

    # The Origin legend box does not re-flow after a font change (entries overlap), and its
    # geometry is not writable through COM. Use coloured key text in the headroom instead.
    keyscript = "win -a %s; layer -s 1; legend.show=0;" % graph
    if compare:
        for k, s in enumerate(series_style[:len(names)]):
            glyph = ""  # solid/dashed is stated in the caption; keys stay plain coloured names
            keyscript += ' label -p %.1f (0-9.0) "%s"; text.fsize=%d; text.font=%d;' % (
                1.0 + 30.0 * k, glyph + s.get("label", names[k]), fp["legend"], font_idx)
    m.call("origin_labtalk", {"script": keyscript})

    app = w.Dispatch("Origin.ApplicationSI")
    gp = page(app, graph)
    key_names = []
    if gp is not None:
        want = {}
        if compare:
            for k, s in enumerate(series_style[:len(names)]):
                c = s["color"].lstrip("#")
                want[s.get("label", names[k])] = (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))
        for o in object_list(gp):
            try:
                o.SetNumProp("font", font_idx)
                nmobj = str(o.Name)
                label_txt = str(o.Text).strip()
                if label_txt in want:
                    o.SetNumProp("fsize", float(fp["legend"]))
                    key_names.append((nmobj, want[label_txt]))
                else:
                    o.SetNumProp("fsize", float(fp["node_label"]))
            except Exception:
                pass
    if key_names:
        col = "win -a %s; layer -s 1;" % graph
        for nmobj, (r, g, b) in key_names:
            col += "%s.color=color(%d,%d,%d);" % (nmobj, r, g, b)
        m.call("origin_labtalk", {"script": col})

    base = os.path.join(args.outdir, "phonon")
    C("origin_export", {"graph": graph, "file_path": base + ".png", "format": "png",
                        "width": st["export"]["png_width_px"]})
    if st["export"].get("pdf"):
        C("origin_export", {"graph": graph, "file_path": base + ".pdf", "format": "pdf"})
    if args.opju:
        C("origin_save_project", {"file_path": args.opju})
    m.close()
    print("graph", graph, "series", names, "branches", nbr, "->", base + ".png")


if __name__ == "__main__":
    main()
