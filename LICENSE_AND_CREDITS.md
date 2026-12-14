# 使用边界与来源 / Rights and provenance

**私有试测，限获授权的评测人员使用。不要将本仓库设为公开，不用于模型训练。**

本包依据出题人提供的人工扒谱工程及对应录音制作。仓库只含用于十道题的 WAV 片段、触发谱和评测资料。原录音、伴奏、分离音及衍生转录的公开再分发许可尚未核实。仓库访问权限不是版权许可；本文件不授予任何开源、训练或再分发权利。代码和文档也未在此另行授予开源许可。

- `tasks/<ID>/private/sources.json`：原文件名与 SHA-256、工程轨名、速度点、截取范围、版本校时、输出音频哈希。这里只保留文件名，不提供原件下载链接。
- `tasks/<ID>/private/source_notes.csv`：选段事件。编辑题的 `changes.csv` 记录从草稿到候选参考稿的差异。
- 对外发布前逐项确认词曲、录音、伴奏、分离音、转录及其他必要许可，补齐署名与授权记录；无法确认的素材应替换并重做依赖它的题目、参考答案与测试。

**Private evaluation only. No model training.** This pack derives from supplied recordings and human transcriptions. Access to this repository is not a grant of rights to redistribute, sublicense or train on the contents. No open-source license is granted here. Audio, instrumental versions, separated stems and derived notation have not been cleared for public redistribution. Source basenames, hashes, transformations and alignment notes are in each task’s `private/sources.json`. Confirm rights and credits before any wider release.
