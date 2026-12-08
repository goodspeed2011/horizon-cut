# Korea: 한국의 결

> **现状。** 下文写的是版本 3；现行的片子是版本 6。版本 10（版本 6 的画面，配上带人声的新音乐）正在等制作者的结论。完整的经过在 `docs/worklog.md`，可以重复使用的流程在 `docs/PIPELINE.md`。

**모든 것에는 저마다의 결**

一部二十秒的短片。결（*gyeol*）是韩语里的一个词，指事物的纹理：木头的纹理、布的织纹、水的波纹（물결）、气息的流动（숨결）。片子走过三十八样韩国的东西，每一样里都有一条曲线像地平线一样横过画面：黎明时庆州的一座王陵、一只月亮罐、无尘室黄光里的一片硅晶圆、一面鼓的鼓皮、焊接火花下的车身顶部、一锅拉面、雪中的茅草屋顶、火箭下的云。旧的和新的轮流出现。镜头全是硬切，越切越快；地平线始终不动；每样东西各有各的动法。

三个词先后立在地平线上：모든 것에는 / 저마다의 / 결（"万物 / 各有 / 其纹理"）。片子以夜里的王陵收尾，画面上是 한국의 결 和 Korea，然后接回它的第一帧。

语言：[English](README.md) · [한국어](README.ko.md) · 中文（本文件）

![版本 3 每个镜头各取一帧，按顺序排列](docs/contact-sheet-v3.jpg)

## 想法从哪里来

这部片子的剪法参照 Anthropic 的 Claude Opus 5.5 发布片：只用硬切；每个镜头里有一条弧线，弧顶落在画面的同一条线上；镜头越来越短；单个的词立在这条线上。我们测量了那部片子，剪辑的数字取自它（`docs/rules.md`）；我们 38 个镜头的长度就是它的镜头长度。这里没有用它的任何画面、声音和文字，本项目和 Anthropic 没有关系。

属于我们的：主题、画面、动态、文字、声音，以及这个仓库里的全部代码。

## 三个版本

版本 1 和版本 2 建立在另一个想法上（"月亮处处升起"）：一件圆形东西的上半部分放在画面中央，衬着纯色底，是一张静态图。拼到一起，就是一排东西。什么都不动，弧线和参照片里的地平线不是一回事，字也平淡。版本 3 从测量到的东西重新开始：

- 弧线是一条横贯整个画面的地平线，立在它上面和它后面的东西说明这是什么；
- 每张画面都是一个场景，有光、有纵深、有地点，不是纯色上的一件东西；
- 每个镜头都在动，摄影机始终不动；
- 文字用衬线字体排，立在线上；
- 有声音：每个切点一个拨弦音，每个词进来时一声鼓，标题出现时一声锣。

`docs/worklog.md` 里有完整的经过，包括出过的错。

## 怎么做出来的

| 步骤 | 做什么 | 用什么 |
|---|---|---|
| 1. 测量参照片 | 切点在哪里，弧线落在哪里，每个镜头多长，词从哪里进来 | PostLumina（`scenes` 分析、QC）、`tools/cuts.py`、`tools/arc.py`、`tools/measure_film.py` |
| 2. 选题材 | 一份韩国事物的清单，每样东西自身的轮廓都能成为地平线；每一项都对照实物的样子核对 | `prompts/candidates-v4.json` |
| 3. 写提示词 | 构图、质感和不出现文字的规则用同一套措辞；清单里只写这件东西是什么、在哪里 | `tools/prompt_sheet.py` → `prompts/candidates-v4.md` |
| 4. 做画面 | 每个题材一张静态图；弧线、东西或质感不对时重做 | OpenAI 的图像模型，通过 Codex 内置的图像工具 |
| 5. 锁定弧线 | 在每张静态图里找到弧线，算出裁切范围，让弧顶落在画面正中、一半高度的位置；只做缩放和平移。把裁切范围裁出来，缩放到 1920 x 1080，就是起始帧 | `tools/arc.py`、`tools/lock.py`、`tools/lock_recipe.py`；裁切用 PostLumina |
| 6. 让画面动起来 | 每张起始帧变成一段四秒的片段。提示词写明什么在动，也写明摄影机、构图和弧线都留在原处 | fal 上的 Veo 3.1 Lite（图生视频），通过 `tools/gen_video.py` 和 `prompts/motion-v1.json` |
| 7. 选帧 | 从每段片段里选出一段连续的帧：弧线一直留在线上，而且发生的事最多；然后在这一段里重新读弧线，弧线偏离了线的片段就裁切 | `tools/clip_window.py` → `edits/cut-v3.json` |
| 8. 文字 | 三个词和两个标题，由代码画成一个透明图层 | `tools/titles.py` |
| 9. 声音 | 把伽倻琴、长鼓和锣（징）的短录音切成一下一下的单音，再把这些单音放到切点上 | 录音用 fal 上的 Lyria 3（`tools/gen_music.py`、`prompts/sound-v1.json`）；其余用 `tools/sound.py` 和 `edits/sound-v1.json` |
| 10. 组装 | 从片段里取出每个镜头的帧，用硬切把镜头接起来，把文字叠在片子上，给整片加上颗粒，配上声音 | PostLumina，滤镜图由 `tools/film_graph.py` 写出 |
| 11. 检查 | 切点在正确的帧上，弧线在线上，没有闪烁，没有丢帧或重复帧，响度；一张每个镜头各取一帧的图 | `tools/measure_film.py`、PostLumina QC、`tools/contact_sheet.py` |

命令在 `docs/REPLICATE.md` 里。`docs/worklog.md` 是日记：每一步、花了多少钱、跑了哪些 PostLumina 任务、查出了什么，包括出过的错。

## 仓库里有什么

```
tools/     the gauges, the lock, the prompt composer, the callers of the models, the sound, the lettering
tests/     tests for all of the above (pytest)
prompts/   the subject lists, the picture prompts, the motion prompts and the sound prompts, every version
edits/     edit lists, lock recipes, hand-set lock hints, the score of the sound
docs/      the rules of the cut, how to replicate, the work log, a contact sheet of the film
costs/     every paid generation call, one line each
```

画面、片段、声音和渲染结果不在仓库里（见 `.gitignore`）；它们由上面这些文件生成。

## 需要什么

- Python 3.11 或更高版本，带 `numpy` 和 `pillow`（`pyproject.toml`）；测试用 `pytest`。
- 路径上有 `ffmpeg` 和 `ffprobe`。
- PostLumina，用来做媒体任务：导入文件、裁切静态图、从片段里取出镜头、拼接、收尾处理、响度、QC。
- 一个做画面的图像模型。`prompts/` 里的提示词可以配任何模型使用。
- 一个 fal 账号，用来做片段和录音；它的密钥放在环境变量 `FAL_KEY` 里。
- 一款韩文衬线字体。我们用的是 NAVER 的 MaruBuri SemiBold，它以 SIL Open Font License 1.1 发布。字体文件不在本仓库里；`tools/titles.py` 接收它的路径。

```
python -m venv .venv && .venv/bin/pip install numpy pillow pytest
.venv/bin/python -m pytest -q
```

## 模型和花费

| 项目 | 模型 | 花费 |
|---|---|---|
| 片中的画面 | OpenAI 的图像模型，通过 Codex 内置的图像工具。这个工具不报告模型的版本 | 包含在订阅里 |
| 用一个镜头比较三个图生视频模型 | Veo 3.1 Lite、Kling 4.0 Flash、Seedance 2.5 Flash，都在 fal 上 | $1.69 |
| 动态：另外 37 段片段和两段重做（第 38 段是比较时的那段 Veo 片段） | fal 上的 Veo 3.1 Lite，1080p，无声，每秒 $0.05 | $8.00 |
| 三种乐器和一段背景的录音 | fal 上的 Lyria 3，四段录音 | $0.16 |
| 成片拼好之后又用一个镜头试了两个图生视频模型（不在片中） | HappyWan、Seedance 2.5，都在 fal 上，720p | $2.09 |
| 版本 1 的十二张对比图（不在片中） | fal 上的 Seedream 5.5 | $0.36 |
| 题材调研、提示词、代码、剪辑 | Claude（Claude Code） | 不计 |

版本 3 的生成调用花了 $9.85；加上版本 1 的对比图和之后的两次模型试验，整个项目目前是 $12.30。

所有付费调用都经过 `tools/fal_client.py`：它先查价格，超过每批上限的调用就拒绝，服务一接受请求就往 `costs/cost_log.jsonl` 写一行。

片中所有的画面和所有的动态都由 AI 生成，用来剪出声音的乐器录音也是。片中没有出现人脸，屏幕上也没有生成出来的文字：每个字都由代码绘制。

## 现状

版本 3 已组装完成：38 个镜头，502 帧，20.08 秒，有声音（`edits/cut-v3.json`、`edits/sound-v1.json`）。

已检查：37 个切点都在剪辑清单写的帧上；每条弧线的顶都落在线上，误差在 `docs/rules.md` 第 3 条规则的容差之内（十个镜头做了高度校正）；PostLumina 的 QC 报告没有闪烁风险，没有重复帧或丢帧，没有黑画面或定格画面。

未解决：

- 还没有人听过。声音是做出来、量出来的（-17.2 LUFS，真峰值 -1.0 dBTP），没有听过；音乐好不好，要由人来说。
- QC 把落在剪点上的几声鼓读成了咔嗒声。在有人听过之前保持原样。
- 片子的响度比一般的网络视频低大约 3 dB。发布用的是另一个文件 `cut-v3-x.mp4`：画面原样不动，声音提高 3.25 dB，限幅在 -1.5 dBFS（-14.1 LUFS，真峰值 -1.5 dBTP）。限幅只作用在七下击奏上，占全片时长的 0.06%。
