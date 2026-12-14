---
name: phonon-dispersion
description: Draw phonon dispersion (frequency vs k-path) in Origin from phonopy/phono3py output — normalised segment-x, node text labels with vertical guides, acoustic branches pinned to zero at Gamma, single-colour or two-pressure solid/dashed comparison, Times New Roman via font index 250. Use for 声子谱/声子色散/phonon dispersion/phonon band.
---

# Phonon dispersion (声子色散)

Parent library: https://github.com/hiean-slh/physics-plot-formats
Shared rules: `core/hard-rules.md`, `core/origin-api.md`, `core/qa.md`.

## When to use

- phonopy `band.yaml` / `band.dat`, phono3py band output, or a wide CSV (col0 = path coordinate).
- One pressure (single colour) or several pressures overlaid (solid vs dashed).
- Not for phonon DOS (separate format) and not for thermal conductivity `kappa(T)`.

## Pipeline

```bash
python extract_phonon.py --input band.yaml --out payload.json --unit THZ \
    --labels G M K G A L H A --series "0 GPa" --natoms 10

python build_phonon_origin.py --payload payload.json --style style.json \
    --outdir fig --opju fig/phonon.opju

python verify_phonon.py --payload payload.json --png fig/phonon.png --pdf fig/phonon.pdf
```

To overlay a second pressure, merge into `payload["freqs"]` (same `x`, same `nodes`) and
list the two series in `style.json -> series_compare`.

## Data contract

```json
{"unit":"THz","x":[0,0.04,...],"nodes":[[0,"Γ"],[25,"M"],...],
 "freqs":{"0 GPa":[[f1..f30],...],"3 GPa":[[...]]},
 "meta":{"nbranch":30,"nq":176,"natoms":10}}
```

- `x` may be raw phonopy `distance`; the builder remaps it to `0..N-1` (one unit per segment)
  so figures are comparable across pressures and cells.
- `nodes[0][0]` must be 0; node order must match `style.json -> path.labels`.
- Bands go **inside** one series as columns, never NaN-separated, so every branch is an
  independent plot object and can be styled/legended separately.

## Layout (values live in style.json — do not improvise)

| item | value |
|---|---|
| page | 29.53 × 18.6 cm requested; Origin keeps the page aspect and lands on 26.23 × 18.6 (font scale 0.888) |
| layer | left ≥ 23 / top 6 / width 71 / height 83 (%) — the left margin must stay wide enough for a 46 pt y title |
| x | real `distance`, grid increment 0.05, native labels hidden (1 pt), node texts on the gridlines |
| nodes | Γ M K Γ A L H A (configurable) |
| y | 0 … 10 THz, increment 2, title `Frequency (THz)` |
| single | `#006BAC` width index 5 |
| compare | `#E37921` solid (line.type 1) + `#006BAC` dashed (line.type 6), legend built from `\l(n)` |
| frame | four sides 5 pt equal |
| ticks | inward (mask 1), 6 pt, 1 minor |
| font | Times New Roman = **index 250** |
| size | tick 45 / axis title 46 (capped) / node 45 / legend 45, all × 0.888 after the page rescale |
| export | PNG 3489 px + PDF |

## Changelog

- **1.2.0** — recalibrated against the author's real project `0-3GPa_phonon_dispersion.opju`:
  page 29.53×18.6 (aspect-locked to 26.23×18.6), layer left ≥ 23 %, node labels as free text on
  the 0.05 grid, dashed comparison curves via `line.type=6`, font sizes ×0.888, y title capped at
  46 pt. `verify_phonon.py` now accepts segment-wise `x` (equal values at joints), branch-major
  payloads, and reports empty branch columns as warnings.
- **1.1.0** — added the branch-major payload path and the two-pressure solid/dashed comparison.
- **1.0.0** — first release (normalised segment x, node texts, inward ticks, TNR 250).

## Hard rules (measured, not guessed)

- Font only via numeric index: TNR = **250**, 1 = SimSun, 90 = Book Antiqua. `.font$` is a no-op.
  Verify by exporting **SVG** and reading `font-family`, or PDF `get_fonts()`.
- Equal frame: set `layer.x/y/x2/y2.thickness` all four; `x/y` alone only thickens bottom/left.
- Inward ticks: `layer.x.ticks=1` (mask: 1 in, 2 out, 4 minor-in, 8 minor-out), same for x2/y2.
- Node labels are free text objects: `label -p <pct> 103 "<node>"; text.fsize=…` in layer
  percent, sitting on the gridlines. Hide the numeric x labels with `label_font_pt = 1`.
- **`text.fsize` only sticks on the first text created in a LabTalk loop** (measured: Text=40,
  Text1..7=14). After the loop, walk `GraphObjects` whose name starts with `Text` and
  `SetNumProp("fsize"/"font")` on each one.
- **The x tick-label dataset route is a dead end**: `origin_write_data` turns Γ into `??`
  and `layer.x.label.dataset$` reads back mangled; free text placed on the grid is what the
  reference project actually uses.
- **`yl.x` / `yl.y` are not writable** (silent no-op, exported image unchanged). The axis title
  is placed by Origin itself: it is clipped whenever the left margin is narrower than
  tick-label width + title height. Fix by widening the layer left to ≥ 23 % and capping the
  title at 46 pt, not by moving the title.
- **Page size is aspect-locked**: `origin_edit_page` changes one edge and Origin rescales the
  other, so (29.53, 18.6) always lands on 26.23 × 18.6. Compensate: divide layer left/width by
  `k = 26.23/29.53` and multiply every font size by `k`.
- **Dashed curves need `line.type = 6`** on the DataPlot (`line.style` does nothing); set it
  together with `line.width` through COM after plotting.
- A branch column that is present but empty (a leftover in the source workbook) is dropped with
  a warning by `verify_phonon.py`; `meta.nbranch` is then one larger than the curves drawn.

## Pitfalls

1. **Unit mixing** — meV and THz in one project is the classic error. One unit per figure,
   `1 THz = 4.135667 meV`; put the conversion in the caption if you switch.
2. Acoustic branches must be ~0 at Γ (three of them). If not, the q-path or the force constants
   are wrong — do not "fix" it by clipping the axis.
3. Negative (imaginary) frequencies are a physical result, not a plotting bug: keep the sign,
   extend `y.from` below 0, and say so in the caption.
4. `segment_nqpoint` gives node indices by cumulative sum; off-by-one shifts every label.
5. Do not use NaN separators between segments — Origin drops the row and the guide lines shift.
6. A stray oversized glyph at the page's top-left corner can be a page-level object outside the
   layer (survives `del -o`); export clipped to layer, or rebuild the page.

## Acceptance

- `verify_phonon.py` prints `RESULT: OK` (monotone x, 3N branches, 3 acoustic ≈ 0 at Γ, no negatives).
- PDF fonts are only `TimesNewRomanPSMT`; frame equal on four sides; node labels not clipped.
- Legend entries equal series labels, no title inside the axes.
