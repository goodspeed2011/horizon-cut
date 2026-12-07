# Korea：月亮处处升起

**어디에나 달이 뜬다**

一部约二十秒的短片。每个镜头里，都有一个来自韩国的圆形事物像月亮一样从画面底部升起：一只白瓷月亮罐、庆州的一座王陵、
一片硅晶圆、一锅拉面、一顶纱帽（갓）、火箭下的烟。镜头之间全是硬切，曲线始终不动，变的只有那件东西。
旧物和新物轮流出现。结尾处，月亮退后，变成“한국”一词里“ㅎ”的圆圈。

语言：[English](README.md) · [한국어](README.ko.md) · 中文（本文件）

![版本 2 的各个镜头，按顺序排列](docs/contact-sheet-v2.jpg)

## 想法的来源

这部片子的剪法参照 Anthropic 的 Claude Opus 5.5 发布片：只用硬切，每个镜头里都有一条弧线，弧线的顶端落在画面的同一条线上。
我们测量了那部片子，从中取得了它剪辑所用的数字（`docs/rules.md`）。这里没有使用它的任何画面、声音和文字，
本项目与 Anthropic 没有任何关系。

属于我们的有：主题、月亮、画面、文字、字标，以及本仓库里的所有代码。
我们还改动了弧线的形状。在参照片里，它是横贯整个画面的一条地平线；我们最初的画面就是这样构图的，结果没有人看得出画的是什么。
在这里，弧线是立在画面中央的一件圆形事物的上半部分，这样人们就能认出那件东西。

## 制作过程

| 步骤 | 做什么 | 用什么 |
|---|---|---|
| 1. 测量参照片 | 切点在哪里，弧线在哪里，每个镜头多长 | PostLumina（`scenes` 分析、QC）、`tools/cuts.py`、`tools/arc.py`、`tools/measure_film.py` |
| 2. 选择主题 | 一份天然是圆形的韩国事物清单，每一项都对照实物的样子核对过 | `prompts/candidates-v3.json` |
| 3. 写提示词 | 构图、质感和不出现文字的规则用同一套措辞，清单里只写那件东西是什么 | `tools/prompt_sheet.py` → `prompts/candidates-v3.md` |
| 4. 制作画面 | 每个主题一张静态图 | OpenAI 的图像模型，通过 Codex 内置的图像工具 |
| 5. 锁定弧线 | 在每张静态图里找到弧线，算出裁切方式，使弧线顶端落在画面正中、一半高度的位置。只做缩放和平移；弧线在单色背景上位置偏高时，把背景向上延续 | `tools/arc.py`、`tools/lock.py`、`tools/lock_recipe.py`、`tools/backdrop.py` |
| 6. 剪辑 | 一份列出各镜头及其帧数长度的剪辑清单 | `edits/cut-v*.json` |
| 7. 组装 | 裁切静态图，做成精确长度的片段，用硬切连接 | PostLumina |
| 8. 代码镜头 | 带文字的镜头和结尾的字标由代码绘制 | `tools/render_cut.py`、`tools/wordmark.py` |
| 9. 检查 | 切点在正确的帧上，弧线在线上，没有闪烁，没有丢帧或重复帧；另出一张每个镜头各取一帧的总览图 | `tools/measure_film.py`、PostLumina QC、`tools/contact_sheet.py` |

命令见 `docs/REPLICATE.md`。`docs/worklog.md` 是工作日记：每一步、花了多少钱、跑了哪些 PostLumina 任务、查出了什么，
包括出过的错。

## 仓库里有什么

```
tools/     the gauges, the lock, the prompt composer, the renderer, the cost guard
tests/     tests for all of the above (pytest)
prompts/   the subject lists and the prompts made from them, every version
edits/     edit lists, lock recipes and hand-set lock points
docs/      the rules of the cut, how to replicate, the work log, a contact sheet of the film
costs/     every paid generation call, one line each
```

画面、片段和渲染结果不在仓库里（见 `.gitignore`），它们由上面这些文件生成。

## 环境要求

- Python 3.11 或更高版本，以及 `numpy` 和 `pillow`（`pyproject.toml`）；测试需要 `pytest`。
- 路径中有 `ffmpeg` 和 `ffprobe`。
- 媒体任务需要 PostLumina：复制文件、裁切、做片段、拼接、QC。没有它的话，
  `tools/render_cut.py` 也可以单独用静态图和锁定配方渲染整部片子。
- 一个用来生成画面的图像模型。`prompts/` 里的提示词可以配任何模型使用。
- 开头三个词需要一种韩文字体（我们用的是 Nanum Myeongjo）。结尾的字标不需要字体，它由线条和一个圆绘制。

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

## 模型与费用

| 项目 | 模型 | 费用 |
|---|---|---|
| 片中的画面 | OpenAI 的图像模型，通过 Codex 内置的图像工具。该工具不报告模型的版本 | 包含在订阅中 |
| 第一份清单里的十二张对比图（不在片中） | fal 上的 Seedream 5.5 | $0.36 |
| 主题调研、提示词、代码、剪辑 | Claude（Claude Code） | 不计 |

所有付费调用都经过 `tools/fal_client.py`。它先查询价格，超过每批上限就拒绝，并往 `costs/cost_log.jsonl` 写一行记录。

片中所有画面都由 AI 生成。没有一张出现真人，也没有一张含有生成出来的文字：屏幕上的每个字都由代码绘制。

## 现状

版本 2 已组装完成：35 个镜头加结尾字标，494 帧，19.8 秒（`edits/cut-v2.json`）。它由静态图构成，没有声音。

仍未完成的：

- 动态。版本 2 里的蒸汽、火和烟是静止的（`docs/rules.md` 的规则 6）。
- 声音。
- 月亮。第一个镜头里的满月和结尾段落里的整轮月亮都是生成的画面，所以表面不是真实月球的样子。它们将换成照片。
- 做出来但没有放进片子的主题有九个；哪九个、为什么，见 `docs/worklog.md`。
