# Origin 通道：LabTalk / COM / MCP 实测配方

Origin 的属性设置有三条通道，**能不能生效差异极大**。本文只写验证过能用的写法。
环境：Origin 2025b（英文界面）+ origin-mcp（stdio JSON-RPC）+ win32com。

## 1. 字体：只认数字索引

```labtalk
win -a Graph1; layer -s 1;
Text1.font = 250;          // 文本对象
layer.x.label.font = 250;  // 刻度数字
layer.y.label.font = 250;
layer.x2.label.font = 250; layer.y2.label.font = 250;
```

- `Times New Roman = 250`；251–255 是 Baltic/CE/CYR/Greek/TUR 变体。
- **0 = 3ds 符号字体**（怪字符来源），**1 = 宋体**（默认），**90 = Book Antiqua**（Palatino 克隆，极易被误当成 TNR）。
- 死路：`text.font$ = "Times New Roman"`、`fontname$`、`SetStrProp("font", ...)`（会把属性污染成 65536）。字符串通道对文本对象**完全无效**，改前改后逐像素零差异。
- 换机器/换版本索引会变，用第 7 节的方法重建索引表。

## 2. 四边等宽

```labtalk
win -a Graph1; layer -s 1;
layer.x.thickness = 4;   // 只影响下边
layer.y.thickness = 4;   // 只影响左边
layer.x2.thickness = 4;  // 上边
layer.y2.thickness = 4;  // 右边
```

只写 x/y 时实测 L16 R4 T4 B16 px——上、右是独立对象。

## 3. 刻度朝内

`layer.axis.ticks` 是**位掩码**：1 = 主刻度向内，2 = 主刻度向外，4 = 次刻度向内，8 = 次刻度向外，可相加。

```labtalk
layer.x.ticks = 1; layer.y.ticks = 1;
layer.x2.ticks = 1; layer.y2.ticks = 1;
```

死路：`ticklength` 给负值 = 内外都有且标签压线；`tickdir`/`tickstyle`/`ticks.major.style` 全部无效；
`majorTicks = 0` 会把刻度整个关掉。**候选属性每个都换新图测，不要在同一张图上累加**。

## 4. 文本标注：坐标是图层百分比

```labtalk
label -p 2 (0-9) "( a ) 0 GPa"; text.fsize=26; text.bold=1;
```

- x、y 都是**图层百分比**；锚点在**左上角**；y 由顶部往下计。
- 负值必须写成表达式 `(0-9)`：直接写 `-9` 会被当成命令行选项，文本变成 `9 "..."` 并带字面引号。
- 字号用 `text.fsize`（`label.fsize` 无效）；加粗用 `text.bold`。
- 每层一次 call：一条 LabTalk 脚本里任何语句报错都会中断后续语句。

## 5. 注释对象（COM `origin_annotate`）

- 命名规则：第一条叫 `Text`，之后 `Text1`、`Text2`…（不是从 Text1 开始）。
- **`size` 参数不可信**：实测全部落成默认 14 pt。必须事后补设：

```python
o.SetNumProp("font", 250.0)
o.SetNumProp("fsize", 24.0)
o.SetNumProp("x1", cx - o.GetNumProp("dx") / 2.0)   # 左上角锚点 → 用 dx 反算居中
```

- 首尾标签要夹进 `[dx/2 + 0.02, xmax - dx/2 - 0.02]`，否则首字被图层框裁掉（Γ 只剩半截，看着像 `C`）。

## 6. 轴标题

- 用 MCP `origin_edit_axis(title=...)`（走 COM），`layer.y.title$ = "..."` 写不进去。
- 富文本上下标可用 `E\-(VBM)` 这种 LaTeX 式写法；但 `$_{VBM}$` 会原样显示。
- 轴标题字号：`layer.y.title.fsize` 在 2025b 上设了不生效，改用「框内左上角横排标题」或接受默认，
  并在 `SKILL.md` 的「已知偏离」里记一笔。

## 7. 验证字体（唯一可信通道）

```python
origin_export(graph="Graph1", file_path="chk.svg", format="svg")
# SVG 每个 <text> 都带 font-family
```

重建索引表：新建 6 个图页，每页 50 个文本对象，内容 `K%03d Hamburgefonstiv`；
逐对象 `SetNumProp("font", k)`，k = 0…299；每页导一次 SVG，正则反查
`<text[^>]*font-family="([^"]*)"[^>]*>([^<]*K\d{3})` → 得 `idx → font-family`。

PDF 是 Type3 无 `/BaseFont`、`.opju` 是压缩二进制、PNG 只能看像素——三者都不能用于验收。

## 8. 页面尺寸

`origin_edit_page(page_size_cm={...})` 的**宽度写入不准**（请求 10.0 得到 10.575，请求 18.3 得到 21.154），高度准确。
必须「设置 → 读回 → 按比例修正」迭代到目标值；导出的 PNG 长宽比与读回值一致，说明读回是真的。

## 9. MCP 工具要点

| 工具 | 关键点 |
|---|---|
| `origin_plot_template(template="multi_panel")` | 一次建多层面板；不吃 `legend_mode` |
| `origin_plot` | 必须传已存在的工作表 `worksheet="[Book5]Sheet1"`；**忽略 `graph_name`**，用返回的图名 |
| `origin_write_data` | 只需 `columns`；第一列自动为 X |
| `origin_edit_axis` | 参数是 `from_value`/`to_value`/`props{}`；props 有白名单 |
| `origin_export` | png/tif 走 ImageExport，svg/emf 走 save_fig，两条通道结果可能不同 |
| `origin_manage_pages(action="close", pages=[...])` | 是 `pages` 列表；`rename` 动作会卡死服务，禁用 |

`_AXIS_INT_PROPS` 白名单：`show_grids` `show_axes` `opposite` `tick_length` `reverse` `label_bold`
`label_font_pt` `label_type` `label_decimals` `grid_major_type` `minor_ticks`；浮点只有 `major_increment`。
其余属性一律走 `origin_labtalk`。

## 10. 会话卫生（血泪）

1. **不要用鼠标/键盘自动化操作 Origin 图窗**（`mouse_event`、`Ctrl+A`）。选不中目标，还会把会话搞崩，
   用户侧看到「资源不可用」弹窗。要改属性走 COM / LabTalk。
2. `AttributeError: Item.GetNumProp` = 该 Origin 实例已死，别重试，kill 重启。
3. `app.Load()` 与 `app.Execute('doc -o ...')` 打开 .opju **会无限期阻塞**，不要用；让用户双击打开。
4. 干净重启：`Stop-Process -Name Origin64 -Force` → 等 4–8 s → `Dispatch("Origin.ApplicationSI")` →
   `app.Visible = 1` → `app.NewProject()`（没有 `NewDataProject`）。
5. 长时间建页/改属性会污染会话：出现来源不明的粗大字母、错位文本，**重建页面**而不是试图删它。
   判定：干净会话里 `win -t plot` 的空白图不该有任何多余额外字符。
6. 保存后 Origin 持有 .opju 句柄，复制到交付目录前必须 kill，否则复制静默失败（字节数、时间都不变）。