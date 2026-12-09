# 新增一种物理量格式

## 流程（七步）

1. **取 id**：小写连字符，按物理量命名，不按项目命名：`band-structure`、`dos`、`phonon-dispersion`、`thermal-conductivity`、`phase-diagram`。
2. **复制模板**：`cp -r formats/_template formats/<id>`，改 `style.json` 的 `id`/`title`/`version`。
3. **定版式参数**：页面、图层占页、字号层级、线宽、颜色、坐标范围、刻度策略。**全部写进 `style.json`**，不留在脚本里。
4. **写 `SKILL.md`**：按模板的六节写（适用 / 输入 / 提取 / 版式 / 步骤 / 验收）。每节写「怎么做」，不写「大概」。
5. **跑通一个真实案例**：用真实数据出一张图，PNG + PDF，放进 `assets/preview.png`。
6. **过验收**：`core/qa.md` 全过一遍；把本案例的偏离写进 SKILL.md「已知偏离」。
7. **注册**：在 `index.json` 的 `formats` 数组里加一条；README 的表格加一行。

## 硬性要求

- `style.json` 必须能被另一台机器直接读取使用：数值 + 单位，不写「大约」「略小」。
- 脚本必须能重跑：输入路径、输出目录、参数从命令行传入，不硬编码个人目录。
- 不在图谱里堆版本号：破坏性改版另开 `<id>-v2/`，旧目录保持可用。
- 不覆盖别人的格式：只增不改；必须改时在 PR 描述里列出改前改后数值。

## 目录自检

```
formats/<id>/
  SKILL.md              # 必需
  style.json            # 必需，含 version
  references/*.md       # 至少 1 个（数据提取或坑位）
  scripts/*.py|*.R      # 至少 1 个可重跑脚本
  assets/preview.png    # 建议
```

## 提交信息

`format(<id>): <做了什么>`，例如 `format(band-structure): add 6-pressure batching and gap annotation`。