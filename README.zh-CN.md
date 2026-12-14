# APAU 扒谱任务书 v6.2 · 听辨、校谱与排练交接

[English](README.md) · **简体中文**

[任务书 Excel](docs/APAU_扒谱任务书_v6.xlsx) · [逐题判例与取材](docs/专家反馈与判例.md) · [听审工作台](听审工作台.html) · [操作手册](docs/工程交接.md) · [复测记录](audit/README.md) · [使用范围](LICENSE_AND_CREDITS.md)

**公开练习版，十题，含候选答案。** 想练习，请从下表进入题面，只取对应的 `input/` 文件夹。想评阅，请下载整个仓库，在本机打开听审工作台。`private/` 是评阅资料的目录名，不是访问权限。题目、参考和历史提交均可查阅，不能据此声明未见盲测。可共享仓库链接；素材许可尚未核实，不授予再分发或训练许可。

## 这次解决了什么？

- **判断要落实在谱上。** 5 道 U 题共 40 行短谱、351 枚候选起音。U02 对照两遍第 4–6 小节，U04 分写叠唱上下声部，U05 同时核查共享键盘、投影处低音与主唱空位。只交每行头三音，即使常规字段全对，五题最高 20.36。
- **保留不该动的音，也守住不该响的拍。** 5 道 E 题保护 243 枚起音及各轨整拍留白。以 [E05 可接受的边界稿](examples/E05/positive/) 和 [错轨反例](examples/E05/negative/) 对照：前者只提前 12 ticks，后者把贝斯提示发给了主唱。两者不能同罚。
- **有程序分不等于能交付。** 每段正文要引用两枚实际起音，再由两位评阅者各自判断。缺证据退补，分歧仲裁，破坏关键交接须返工。详见[计分规则](DESIGN_TRANSCRIPTION.md)与 [107 份边界记录](audit/boundaries.json)。
- **测了什么？** 900 组数值方案最高 20.3869，额外给出开发期精确时点的 528 组最高 23.6310。没有独立模型盲测，没有真人听审签字，不能保证任意可编程模型都在 30 分以内。旧参考可查，不能把复交算作从音频完成任务。

## 题目索引

点题号阅读题面。时间从该题 WAV 第一帧起算；难度为设计分级，未用模型盲测校准。

| 题号 | 级别 | 秒 | 要解决的现场问题 | 除混音外的输入媒体 |
|---|:---:|---:|---|---|
| [U01](tasks/U01/input/prompt.md) | L2 | 16.000 | 弦乐缩编：两把小提琴能否平行移调？ | — |
| [U02](tasks/U02/input/prompt.md) | L2 | 117.000 | 贝斯再现：六小节能否原样复用？ | — |
| [U03](tasks/U03/input/prompt.md) | L2 | 44.000 | 过门排练：循环从哪一拍开始？ | — |
| [U04](tasks/U04/input/prompt.md) | L3 | 54.000 | 副歌移调：哪一个长音最先失配？ | — |
| [U05](tasks/U05/input/prompt.md) | L3 | 155.000 | 带唱版与伴奏版：校时后还缺一句吗？ | `bed.wav` |
| [E01](tasks/E01/input/prompt.md) | L2 | 29.538 | 木琴与导唱：保留错开的应答 | `draft.mid` |
| [E02](tasks/E02/input/prompt.md) | L2 | 26.667 | 吉他双音：从间奏交接到主唱 | `draft.mid`、`bed.wav` |
| [E03](tasks/E03/input/prompt.md) | L3 | 36.364 | 鼓与贝斯：解除错误的联动量化 | `draft.mid` |
| [E04](tasks/E04/input/prompt.md) | L3 | 29.268 | 双路提词：抢拍、轮唱和齐唱 | `draft.mid` |
| [E05](tasks/E05/input/prompt.md) | L3 | 26.667 | 三轨交接：唱尾、吉他答句和返唱 | `draft.mid` |

U 题交 `report.md`；E 题另交 `fixed.mid`。工作簿内有工单、候选量表、逐段保护与引文、判例、签认及素材索引。仍采用 110 个工程中的 10 个，详见[工程使用情况](docs/工程利用率.md)。

## 本地核验与打包

根目录运行，Python 3.11。生成的 `dist/input/` 与 `dist/evaluator/` 各 10 份 ZIP，均带 SHA-256。只打包某题可在命令末尾加 `--task E05`。不要把整仓或评阅包当作无答案题包。

```powershell
python -m pip install -r requirements.lock
python -B -m apau_transcription verify
python -B -m unittest discover -s tests
python -B -m apau_transcription pack --audience input
python -B -m apau_transcription pack --audience evaluator
```

[核验状态](dist/release_status.json)记录范围与未完成项。若参加正式评测，须另行确认组织方格式、素材权利和未见题隔离，不在公开仓库写入已填评阅表或真人资料。
