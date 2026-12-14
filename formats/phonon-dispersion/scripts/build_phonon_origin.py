"""Drive Origin (via origin-mcp) to draw phonon dispersion from a payload.

Payload: extract_phonon.py output (unit THz or MEV, one or more series).
Style  : ../style.json  (calibrated on the author's real project
         0-3GPa_phonon_dispersion.opju, 2026-08-25)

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
    """All Text objects in creation order (Text, Text1, ...)."""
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
    """Map a raw path coordinate onto 0..N-1 (one unit per segment)."""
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

    xcfg = st["axes"]["x"]
    mode = xcfg.get("mode", "distance")
    nodes = pl["nodes"]
    if mode == "segment":
        xs = normalise_x(pl["x"], nodes)
        x_from, x_to = 0.0, float(len(nodes) - 1)
    else:
        xs = [float(v) for v in pl["x"]]
        x_from, x_to = xs[0], xs[-1]
    x_inc = xcfg.get("increment", (x_to - x_from) / float(max(len(nodes) - 1, 1)))

    names = list(pl["freqs"].keys())
    compare = len(names) > 1
    series_style = st["series_compare"] if compare else [st["series_single"]]
    nbr = pl["meta"]["nbranch"]
    fp = st["font_pt"]
    font_idx = float(st["font"]["origin_index"])

    m = MCP()

    def C(tool, payload):
        try:
            return json.loads(m.call(tool, payload))
        except Exception:
            return {}

    nq = len(xs)
    cols = {"q": xs}
    for k, nm in enumerate(names):
        data = pl["freqs"][nm]
        # Accept both orientations of the payload: branch-major (list of branches, each
        # holding one value per q point) and q-major (list of q rows, each holding 3N values).
        branch_major = (len(data) == nbr and len(data[0]) == nq)
        for j in range(nbr):
            if branch_major:
                col = [float(v) for v in data[j]]
            else:
                col = [row[j] if j < len(row) else None for row in data]
            cols["f%d_%d" % (k, j)] = col
    info = C("origin_write_data", {"columns": cols})
    ws = info["worksheet"]
    graph = C("origin_plot", {"worksheet": ws, "plot_type": "line"})["graph"]

    tw, thh = st["page_cm"]
    lp = st["layer_pct"]
    C("origin_edit_page", {"graph": graph,
                           "page_size_cm": {"width": tw, "height": thh}})
    # Origin resizes page width and height with a single uniform zoom factor, so the realised
    # page can end up smaller than requested. Measure it, then (a) re-express the layer box so
    # the physical margins of the spec are preserved and (b) scale every point size by the same
    # factor, which keeps the typography proportional to the page.
    li = C("origin_layout_info", {"graph": graph})
    pc = (li or {}).get("page_cm") or {}
    aw, ah = pc.get("width_cm"), pc.get("height_cm")
    k = 1.0
    fp = dict(fp)
    if aw and ah:
        k = float(aw) / float(tw)
        lay = {"left": max(float(lp["left"]) / k, 23.0), "top": float(lp["top"]),
               "width": float(lp["width"]) / k, "height": float(lp["height"])}
        lay["width"] = min(lay["width"], 100.0 - lay["left"] - 3.0)
        C("origin_edit_page", {"graph": graph, "layer": 0, "layer_geometry_pct": lay})
        if abs(k - 1) > 0.02:
            fp = {key: max(6, int(round(val * k))) for key, val in fp.items()}
            print("page realised %.2f x %.2f cm (spec %.2f x %.2f): font scale %.3f"
                  % (aw, ah, tw, thh, k))
    else:
        C("origin_edit_page", {"graph": graph, "layer": 0, "layer_geometry_pct": lp})

    edits = []
    for k in range(len(names)):
        s = series_style[min(k, len(series_style) - 1)]
        for j in range(nbr):
            edits.append({"layer": 0, "plot": k * nbr + j, "color": s["color"]})
    C("origin_edit_plot", {"graph": graph, "edits": edits})

    y = st["axes"]["y"]
    C("origin_edit_axis", {"graph": graph, "axis": "x",
                           "from_value": x_from, "to_value": x_to, "title": " ",
                           "props": {"major_increment": x_inc,
                                     "tick_length": st["tick"]["length_pt"], "label_font_pt": 1,
                                     "show_grids": st["grid"].get("show_x", 1),
                                     "grid_major_type": st["grid"]["major_type"],
                                     "minor_ticks": st["tick"].get("minor", 1),
                                     "show_axes": 3}})
    C("origin_edit_axis", {"graph": graph, "axis": "y",
                           "from_value": y["from"], "to_value": y["to"], "title": y["title"],
                           "props": {"major_increment": y["increment"],
                                     "tick_length": st["tick"]["length_pt"],
                                     "label_font_pt": fp["tick"],
                                     "show_grids": st["grid"].get("show_y", 0),
                                     "grid_major_type": 1, "minor_ticks": st["tick"].get("minor", 1),
                                     "show_axes": 3}})

    th, tk = st["spine_pt"], st["tick"]["mask"]
    gc = st["grid"].get("color", "#A6A6A6").lstrip("#")
    gr, gg, gb = int(gc[0:2], 16), int(gc[2:4], 16), int(gc[4:6], 16)
    m.call("origin_labtalk", {"script": (
        "win -a %s; layer -s 1; "
        "layer.x.thickness=%s; layer.y.thickness=%s; layer.x2.thickness=%s; layer.y2.thickness=%s; "
        "layer.x.ticks=%s; layer.y.ticks=%s; layer.x2.ticks=%s; layer.y2.ticks=%s; "
        "layer.x.label.font=%d; layer.y.label.font=%d; layer.x2.label.font=%d; layer.y2.label.font=%d; "
        "layer.x.grid.color=color(%d,%d,%d); layer.x.grid.majorWidth=%s; "
        "yl.fsize=%d; yl.font=%d; xb.font=%d;")
        % (graph, th, th, th, th, tk, tk, tk, tk, font_idx, font_idx, font_idx, font_idx,
           gr, gg, gb, st["grid"].get("width", 3),
           min(fp["axis_title"], 46), font_idx, font_idx)})

    lab = [n[1] for n in nodes]
    if mode == "distance":
        # Node texts sit on the 0.05 grid lines, exactly like the author's project: numeric
        # tick labels are suppressed (font 1 pt) and free text is placed at the grid values.
        script = "win -a %s; layer -s 1;" % graph
        span = x_to - x_from
        for s, t in enumerate(lab):
            if not t:
                continue
            xv = x_from + s * x_inc
            if xv > x_to + 1e-9:
                break
            px = 100.0 * (xv - x_from) / span
            script += ' label -p %.4f 103.0 "%s"; text.fsize=%d; text.font=%d;' % (
                px, t, fp.get("node_label", fp["tick"]), font_idx)
        m.call("origin_labtalk", {"script": script})
    else:
        # Segment mode: labels sit below the frame, placed in layer-percent coordinates
        # (data-space labels outside the axis range get clamped to the layer centre).
        script = "win -a %s; layer -s 1;" % graph
        for s, t in enumerate(lab):
            if not t:
                continue
            px = 100.0 * s / float(len(lab) - 1)
            script += ' label -p %.4f 104.0 "%s"; text.fsize=%d; text.font=%d;' % (
                px, t, fp.get("node_label", fp["tick"]), font_idx)
        m.call("origin_labtalk", {"script": script})

    if compare:
        txt = "  ".join('\\l(%d) %s' % (k * nbr + 1, s.get("label", names[k]))
                        for k, s in enumerate(series_style[:len(names)]))
        m.call("origin_labtalk", {"script": (
            'win -a %s; layer -s 1; legend.fsize=%d; legend.font=%d; legend.text$="%s"; legend.show=1;'
            % (graph, fp["legend"], font_idx, txt))})
    else:
        m.call("origin_labtalk", {"script": "win -a %s; layer -s 1; legend.show=0;" % graph})

    app = w.Dispatch("Origin.ApplicationSI")
    gp = page(app, graph)
    if gp is not None:
        lay = gp.Layers(0)
        dps = lay.DataPlots
        for k in range(len(names)):
            s = series_style[min(k, len(series_style) - 1)]
            for j in range(nbr):
                idx = k * nbr + j
                if idx >= dps.Count:
                    break
                dp = dps.Item(idx)
                try:
                    if "width_index" in s:
                        dp.SetNumProp("line.width", float(s["width_index"]))
                    if "line_type" in s:
                        dp.SetNumProp("line.type", float(s["line_type"]))
                except Exception:
                    pass
        # Unify the free-text (node) labels: LabTalk's text.fsize only sticks on the
        # first object, so every label coming out of the loop is reset here.
        node_pt = float(fp.get("node_label", fp["tick"]))
        for o in object_list(gp):
            try:
                if str(o.Name).startswith("Text"):
                    o.SetNumProp("fsize", node_pt)
                    o.SetNumProp("font", float(font_idx))
            except Exception:
                pass

        # The y-axis title object is clipped by the page margin at large font sizes,
        # so it is drawn as a rotated free text just left of the frame instead.
        ytitle = ""
        if ytitle:
            m.call("origin_labtalk", {"script": (
                'win -a %s; layer -s 1; label -p -9 42 "%s"; text.rotate=90;' % (graph, ytitle))})
            newest, top = None, -1.0
            for o in object_list(gp):
                nm = str(o.Name)
                if not nm.startswith("Text"):
                    continue
                try:
                    idx = float(nm[4:] or 0)
                except Exception:
                    idx = 0.0
                if idx > top:
                    newest, top = o, idx
            if newest is not None:
                try:
                    newest.SetNumProp("fsize", float(fp["axis_title"]))
                    newest.SetNumProp("font", float(font_idx))
                    newest.SetNumProp("rotate", 90.0)
                except Exception:
                    pass

    base = os.path.join(args.outdir, "phonon")
    C("origin_export", {"graph": graph, "file_path": base + ".png", "format": "png",
                        "width": st["export"]["png_width_px"]})
    if st["export"].get("pdf"):
        C("origin_export", {"graph": graph, "file_path": base + ".pdf", "format": "pdf"})
    if args.opju:
        C("origin_save_project", {"file_path": args.opju})
    m.close()
    print("graph", graph, "series", names, "branches", nbr, "mode", mode, "->", base + ".png")


if __name__ == "__main__":
    main()
