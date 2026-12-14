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
| page | 16 × 12 cm |
| layer | left 14 / top 8 / width 82 / height 80 (%) |
| x | 0 … N−1, increment 1, native labels hidden, gridlines ON at nodes |
| nodes | Γ M K Γ A L H A (configurable) |
| y | 0 … 10 THz, increment 2, title `Frequency (THz)` |
| single | `#006BAC` 0.8 pt |
| compare | `#F08228` solid + `#006BAC` dashed, legend top-right |
| frame | four sides 4 pt equal |
| ticks | inward (mask 1), 6 pt, no minor |
| font | Times New Roman = **index 250** |
| size | tick 20 / axis title 24 / node 22 / legend 18 |
| export | PNG 2400 px + PDF |

## Hard rules (measured, not guessed)

- Font only via numeric index: TNR = **250**, 1 = SimSun, 90 = Book Antiqua. `.font$` is a no-op.
  Verify by exporting **SVG** and reading `font-family`, or PDF `get_fonts()`.
- Equal frame: set `layer.x/y/x2/y2.thickness` all four; `x/y` alone only thickens bottom/left.
- Inward ticks: `layer.x.ticks=1` (mask: 1 in, 2 out, 4 minor-in, 8 minor-out), same for x2/y2.
- Node labels are text objects (annotate), positioned at data `(k, ymin − 0.075·range)`;
  `origin_annotate` ignores `size`, so re-set `fsize` afterwards via COM.
- Hide the numeric x labels with `label_font_pt = 1`, and let the node gridlines provide the guides.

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
