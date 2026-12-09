# 验收清单（所有格式通用）

出图后**逐条**跑，不靠目检替代。

## A. 字体（唯一可信通道：SVG / PDF 内嵌名）

```python
# PDF：读内嵌字体名
import pymupdf
doc = pymupdf.open(path)
fonts = {f[3] for page in doc for f in page.get_fonts(full=True)}
assert all("Times" in x for x in fonts), fonts
```

- SVG 导出后正则统计 `font-family`，应全部含 `Times New Roman`。
- PNG 看不出字体族，**不要**用「看着像」判断（Book Antiqua 与 TNR 在低分辨率下几乎一样）。

## B. 边框与刻度（像素量测，不靠眼）

```python
from PIL import Image
import numpy as np
im = np.array(Image.open(png).convert('L'))
dark = im < 128
# 沿中线扫第一条暗像素 → 左/右/上/下边界；再数游程 → 线宽
```

- 四条边线宽一致（±1 px），刻度在内侧（距框线 18–30 px 区间内应有暗列）。

## C. 内容

- 曲线条数 = 预期条数（NaN 分隔的多列容易少画，务必数一遍）。
- 坐标范围覆盖全部数据且有合理余量；不出现被边框裁掉的标签。
- 标注不压曲线、不越界；面板标签与框线不重叠。

## D. 交付

- 位图 + 矢量各一份，文件名规范，无版本后缀。
- 源工程（.opju / .py）一并保留，能二次编辑。
- 复制前先释放文件句柄（Origin 会锁 .opju）。

## E. 记录

在 `formats/<id>/SKILL.md` 的「已知偏离」里写：本案例偏离规范的地方、原因。
没有偏离就不写，不要为了显得严谨而编。