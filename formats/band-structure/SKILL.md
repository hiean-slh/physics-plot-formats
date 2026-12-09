---
name: band-structure
description: 用 VASP 的 EIGENVAL 路径块画电子能带图 E(k)，每个压力/构型一张，Origin 出图并保留可编辑 .opju。适用于 mBJ/PBE/HSE 能带、带隙随压力演化、高对称点标注。
format_version: 1.0.0
engine: origin-mcp
---

# 电子能带图（Electronic band structure）

## 1. 适用 / 不适用

- 适用：VASP 单次能带计算（`ISTART=0 ICHARG=11` 或 `ICHARG=1` + mBJ），`band/` 目录里有 `EIGENVAL`、`KPOINTS`、`POSCAR`/`CONTCAR`、`HIGH_SYMMETRY_POINTS`。
- 适用：多压力/多构型批量出图，一个条件一张图，版式完全一致。
- 不适用：需要投影/轨道分辨的 fat band（要 `PROCAR` 且 k 点与 EIGENVAL 对齐，本格式不处理）；
- 不适用：只想要一张「带隙 vs 压力」的折线图（那属于 `gap-vs-pressure` 格式）。

## 2. 输入

```
<root>/
  0G/band/    EIGENVAL KPOINTS POSCAR|CONTCAR HIGH_SYMMETRY_POINTS [INCAR]
  1.5G/band/
  ...
```

- `EIGENVAL`：能量与 k 点。**必须**是本次能带运行的结果（用 `KPOINTS` 首行的路径点数校验）。
- `KPOINTS`：第一行是「网格 + 路径」混合参数行，本格式靠它定位路径块起点。
- 参考能级：以全局 VBM 为零点（`E - E_VBM`），不用 E_F（mBJ 下 E_F 位置不可靠）。

## 3. 数据提取（决定成败的三条）

1. `KPOINTS` 首行格式固定：
   `dk  n1 n2 n3  N_irr  dk_path  N_path  n_seg  seeds...`
   → `n_mesh = 第 5 个字段`（0 基索引 4）。**EIGENVAL 前 `n_mesh` 个 k 点是不可约网格，路径点在其后。**
2. `EIGENVAL` 每个 k 块 = 空行 + 4 个数（kx ky kz weight）+ `NBANDS` 行 ×3 列（index, E, occ）。
   stride = `4 + 3*NBANDS`；只看第 2 列。用 `6 + NKPTS*(2+NBANDS)` 校验总行数。
3. 路径 x 用倒格矢算：`b_i = 2π (a_j × a_k)/V`，`|Δk·b|` 累加，单位 1/Å。
   用 `HIGH_SYMMETRY_POINTS` 的分数坐标核对节点位置（与 VASPKIT `KLABELS` 对比，误差应 < 1e-3）。

细节与踩过的坑见 [`references/data-extraction.md`](references/data-extraction.md)。

## 4. 版式（取自 style.json，禁止临场改）

| 项 | 值 |
|---|---|
| 页面 | 20 × 15 cm |
| 图层占页 | left 16.5% / top 8.0% / width 80.5% / height 76.0% |
| x 轴 | 0–9，等段长，10 个节点；原生数字刻度隐藏，节点用文本标注 |
| 节点顺序 | Γ M K Γ A L H A\|L M\|H K（9 段） |
| y 轴 | −3 … 3，步长 1，标题 `Energy (eV)` |
| 曲线 | 单色 `#006BAC`，2.5 pt |
| 高对称点导引线 | 主网格线，`#D9D9D9`，0.5 pt |
| 边框 | 四边 4 pt 等宽 |
| 刻度 | 四边朝内，长 6 pt，无次刻度 |
| 字体 | Times New Roman（Origin 索引 250） |
| 字号 | 刻度 25 / 轴标题 26 / 节点标签 24 / 面板字母 26 / 带隙 22 |
| 面板标签 | `( a ) 0 GPa`，框外左上 |
| 带隙标注 | `0.68 eV` 置于禁带中央 |
| 导出 | PNG 2400 px 宽 + PDF |

## 5. 执行步骤

```bash
# 1) 提取（远端或本地均可，只要目录结构对）
python scripts/extract_bands.py --root <root> \
    --pressures 0G 1.5G 3G 4.5G 6G 7.5G --out work/bands_raw.json

# 2) 生成绘图载荷（等段长 x，NaN 分隔多带）
python scripts/build_payload.py --in work/bands_raw.json --out work/plot9seg.json

# 3) 驱动 Origin 出图（需 origin-mcp 在跑，Origin 已启动）
python scripts/build_bands_origin.py --payload work/plot9seg.json --outdir fig --opju fig/mBJ_bands.opju

# 4) 验收（字体 / 边框 / 刻度）
python scripts/verify_output.py --png fig/band_0_GPa.png --pdf fig/band_0_GPa.pdf
```

## 6. 六个必须记住的坑

1. **跳变段会连出竖线**：9 段路径里 `H→A`、`L→M`、`H→K` 是断开的，若把每段单独画会得到竖直线。
   要么保留整条带让 Origin 自然连竖线（本格式默认，符合用户「表现连续性」的要求），
   要么在段间插 NaN，但**别忘了 NaN 会让 Origin 直接丢弃该行**，间距会塌。
2. **等段长 x 轴**牺牲真实 k 长度比例，换取 6 个压力共用同一组刻度。用途写进图注；不要声称轴是 1/Å。
3. **原生 dataset 刻度文本只显示 N−1 个**（最后一个 tick 被边框裁掉），本格式改用 annotate 文本 + `label_font_pt=1` 隐藏数字刻度。
4. `origin_annotate` 的 `size` 无效，必须事后 `SetNumProp("fsize", ...)` 并重新居中（见 `core/origin-api.md` §5）。
5. 字体只能数字索引 250；验证靠 SVG `font-family`，别靠肉眼。
6. Origin 会话跑几十轮后会污染（左上角冒出来源不明的粗大字符），**重启 Origin 重建**，不要试图删。

## 7. 验收与已知偏离

- 通用项按 [`core/qa.md`](../../core/qa.md)。
- 本格式额外检查：曲线条数 = 预期带数；节点标签不被框裁；带隙数值 = CBM−VBM（保留 2 位）；纵向无断口或竖线落在节点上。
- 已知偏离：x 轴为等段长而非 1/Å（见坑 2）；k 点插值 100 点/段（原文件点数见 `bands_raw.json` 的 `n_path`）。

## 8. 输出

```
fig/band_0_GPa.png  band_0_GPa.pdf  ...  mBJ_bands.opju
work/bands_raw.json      # 原始提取结果（含 k 分数坐标、每带能量）
work/plot9seg.json       # 绘图载荷（等段长 x + NaN 分隔）
```