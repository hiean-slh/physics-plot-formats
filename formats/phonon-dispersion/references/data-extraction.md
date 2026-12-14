# Phonon dispersion — getting the numbers right

## 1. phonopy `band.yaml`

```yaml
segment_nqpoint: [51, 51, 51, 51]      # points per segment, nodes = cumulative sums
phonon:
  - q-position: [0, 0, 0]
    distance: 0.0                       # cumulative path length (arbitrary unit)
    band:
      - {frequency: -0.0012}            # in the unit of the calculation (THz by default)
      - {frequency: 1.8342}
```

- node i index = `sum(segment_nqpoint[:i])` (0-based), the last node index = `nqpoint-1`.
- `frequency` can legitimately be negative (imaginary mode) — keep it.
- phonopy writes THz when `--factor` is not used; meV otherwise (`1 THz = 4.135667 meV`).

## 2. phonopy `band.dat` / VASP-style text

Blocks separated by a blank line, one block per segment; column 0 is the path coordinate,
the rest are frequencies. `extract_phonon.py` splits on blank lines and treats each block
as one segment.

## 3. Wide CSV

```
q,  f1, f2, ..., f30
0.00, 0.000, 0.000, 0.000, 1.83, ...
```

Only `nodes = [[0, "Γ"]]` is inferred; supply the node indices yourself if you need labels
at more than the first point.

## 4. Path and labels

For a hexagonal cell with the standard path

```
Γ(0,0,0) M(1/2,0,0) K(1/3,1/3,0) Γ A(0,0,1/2) L(1/2,0,1/2) H(1/3,1/3,1/2) A
```

pass `--labels G M K G A L H A` (G is normalised to Γ). For a cell with 10 atoms expect
`nbranch = 3 × 10 = 30`.

## 5. Checks before plotting

1. `nq` equals `sum(segment_nqpoint)`.
2. `nbranch == 3 * natoms`.
3. Three smallest |f| at the first node ≈ 0.
4. No NaN, no duplicated `distance` inside a segment (breaks the remap to 0..N−1).
5. Frequencies from a `--mesh` run cannot be used here — the path must be the band run.
