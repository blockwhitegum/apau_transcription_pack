# APAU 扒谱任务书 v6.1 · 听辨、校谱与排练交接

[English](README.md) · **简体中文**

[任务书（Excel）](docs/APAU_扒谱任务书_v6.xlsx) · [听审工作台](听审工作台.html) · [设计与验收](DESIGN_TRANSCRIPTION.md) · [核验状态](dist/release_status.json) · [素材与权利](LICENSE_AND_CREDITS.md)

**评测员私有试测版。** 请将仓库完整下载到本机。Excel、听审页和各题 `private/` 均含候选答案，不能交给受测方。只在获授权的范围内使用单题 `input/`，不用于训练。原录音与衍生谱的公开再分发许可待核实。

**盲测条件**：旧版已经公开，包含可复用的参考谱与 E03 分离音。请在无外网的独立目录中使用新作答包，排除接触过旧题或评审资料的模型及人员。若无法排除旧题暴露，请单独标记，不能将该结果解释为未见样本成绩。

10 个工程对应 10 张独立工单。5 道听辨题要求给出**带时间证据的排练决定和双行短谱**；5 道编辑题要求**修好一份已有错误的多轨 MIDI**，保留正确的音和留白。题面与答卷均为中文。音频共 14 个双声道 24-bit WAV（12 个作答素材、2 个仅评审可用），按每题的主混音计约 8 分 55 秒。

## v6.1 改了什么

- **听辨**：保留 59 个常规字段，另交 40 行短谱（共 339 个候选起音）。每段要同时还原两条线的连续三音型。只答时间、音高或选项，全部答对也只能拿 17.5 分。
- **校谱**：重做五份 `draft.mid`。修复分之外，另核对整段是否可直接使用。E03 的鼓和贝斯分离音改放 `private/`，不进入作答包。
- **代码复测**：旧版 6 题仅程序分就超过 30；计入潜在证据分后有 7 题越线。新版本地 900 组开发测试的单题最高上界为 **26.86**，还没有独立模型盲测。逐题结果和复现命令见[数值复测](audit/README.md)。
- **取材深度**：仍是十题，采用 110 个工程中的 10 个。所选工程参考轨从 38 增至 48。见[工程使用情况](docs/工程利用率.md)。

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

## 先跑一次

从仓库根目录运行。Python 3.11；理解题评分与打包只用标准库。编辑题和完整测试需要 `mido`。安装依赖后可离线操作。

```powershell
python -m pip install -r requirements.lock
python -m apau_transcription verify
python -B -m unittest discover -s tests
python tasks/E03/private/score.py tasks/E03/private/reference
```

示例应返回 `program: 70`、`status: PENDING_REVIEW`、`interval: [70, 100]`、`total: null`。这是候选稿通过了自动检查，**不代表人工听审通过或模型得到满分**。

## 发题、收卷与复核

```powershell
# 仅导出一道作答包；省略 --task 时每题各生成一包
python -m apau_transcription pack --audience input --task U05
# 仅供评测员：逐题打包，包含参考、量表、评分器
python -m apau_transcription pack --audience evaluator
```

- **作答方**：只给 `dist/input/<题号>-input.zip`。先读 `input/prompt.md` 和 `answer_contract.json`。U 题交 `report.md`，E 题另交 `fixed.mid`。两类题都要提供 A–D 四段证据。不要发整个仓库或 `dist/evaluator/`。
- **评测员**：将答卷放在 `work/E03/submission/` 等独立目录，不在受测方目录中运行脚本。先按下例获得可复核段，再按 [E03 验收说明](tasks/E03/private/验收.md) 填写复核记录和判定文件；其他题替换题号即可。
- **出题人**：用本地浏览器打开仓库根目录的 `听审工作台.html`，保持与 `tasks/` 同级。先独立听辨，再展开判据。请在工作簿副本的「证据复核」J 列记录签认；不要直接改动冻结文件。网页不保存票据。工作台的合成提示音只供核查起音，不替代原音频。

```powershell
python tasks/E03/private/score.py work/E03/submission
Copy-Item tasks/E03/private/reviews_template.json work/E03/reviews.json
Copy-Item tasks/E03/private/复核记录.csv work/E03/复核记录.csv
# 填完有效判定后，再运行下一条
python tasks/E03/private/score.py work/E03/submission --reviews work/E03/reviews.json
```

## 试测状态

**94 项自动测试通过**：80 个评分回归用例、5 个交付检查、9 个新版验收检查。两个角色各 10 个 ZIP 已分别生成并校验；压缩包不重复放入 Git。14 个 WAV 与 5 份参考 MIDI 的字节未改，5 份草稿已更新。仓库中工作簿沿用 v6 文件名，当前内容为 v6.1。仓库版移除了电脑绝对路径、内部表单链接和未选入材料的文件名。原 RPP、整库 MP3 与原表保留在本机。

人工听审签认、REAPER 原生重开、真实浏览器播放和独立模型盲测未完成。评分回归中的模拟投票只验证计分逻辑。详见[交接说明](docs/工程交接.md)。
