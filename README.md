# 物理量绘图格式库 · physics-plot-formats

把每一种「物理量 vs 坐标」的图，从**数据提取 → 样式参数 → 绘图脚本 → 验收标准**固化成可复用的格式包（format）。
每个 format 同时是一个 agent skill：`formats/<id>/SKILL.md` 可被 AI 直接加载并执行。

## 为什么按「物理量」切分，而不是按项目

同一物理量在不同材料体系、不同压力/温度下，版式应当一致——读者与审稿人靠版式识别图的类型。
按项目存档会得到 20 个各不相同的能带图；按物理量建档，得到 1 个能被 20 个项目复用的格式。

## 目录结构

```
core/                跨格式硬规则：字体、边框、刻度、导出、验收
formats/<id>/        一个物理量一个包
  SKILL.md           格式说明 + 可执行流程（agent 入口）
  style.json         机器可读参数：页面/图层/字号/颜色/刻度/线宽
  references/        细节文档：数据提取、坑位、验收补充
  scripts/           可运行脚本：提取、驱动绘图、校验输出
  assets/            预览图（可选）
index.json           注册表：有哪些格式、状态、入口
```

## 现有格式

| id | 物理量 | 图型 | 状态 | 版本 |
|---|---|---|---|---|
| [`band-structure`](formats/band-structure/SKILL.md) | 电子能带 E(k) | 单面板能带图，一个压力/构型一张 | stable | 1.0.0 |
| [`phonon-dispersion`](formats/phonon-dispersion/SKILL.md) | 声子色散 ω(q) | 单面板声子谱，单压力或两压力叠加（实/虚线） | stable | 1.0.0 |

## 使用方式

**人**：先读 [`core/hard-rules.md`](core/hard-rules.md) 了解全局规范，再打开对应 `formats/<id>/SKILL.md` 照流程做，
参数一律取 `style.json` 的值，不要临场手调。

**AI/agent**：把 `formats/<id>/SKILL.md` 当作技能加载；脚本路径相对仓库根目录。

## 新增一种格式

复制 `formats/_template/` → 填 `style.json` → 写 `SKILL.md` → 跑通一个真实案例并留下预览图 → 在 `index.json` 注册。
详细步骤与验收标准见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

## 版本约定

- 每个 format 独立版本号，写在 `style.json` 的 `version` 字段。
- 破坏性改版**另开目录** `<id>-v2/`，旧版保留（只增版本、不覆盖）。
- 参数级微调（字号 ±1、线宽 ±0.2）在原目录内升 minor 版本。

## 约定优先级

1. 用户当场指定的要求 > 2. 本库 `core/` 与 `formats/<id>/` 的规范 > 3. 通用审美习惯。
冲突时在 `SKILL.md` 的「已知偏离」里写清理由，不要静默改。

## 许可

MIT，见 [LICENSE](LICENSE)。