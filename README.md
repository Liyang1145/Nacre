# Nacre

**面向 AI 理解与编曲操作、并专注高水准可视化展示的 Windows 本地音乐宿主；导出的 FLP 工程包与五线谱总谱方便人类直接打开编辑、看谱与排练。**

> **快速直达：** [五线谱总谱下载（5 首）](#五线谱总谱下载) · [FL Studio 工程与 MIDI 下载（8 首）](#fl-studio-工程与-midi-下载) · [新手怎么选文件？](#新手怎么选文件) · [从源码运行 Nacre](#本地运行) · [FL Studio 交换说明](docs/FL-Studio.md)

![花与剑的轮舞的小提琴连弓与钢琴卷帘](docs/arrangement.png)

---

## 新手怎么选文件

不知道该下哪一个？按你的用途直接选：

| 你想做什么 | 推荐下载 | 打开方式 |
| --- | --- | --- |
| **看五线谱 / 打印 / iPad 读谱 / 改谱出分谱** | 下方 [五线谱总谱](#五线谱总谱下载) 的 **演奏版 PDF** 或 **一键谱包 ZIP** | 点击 PDF 可在线预览（右上角下载）；`.mscz` 用 MuseScore 4 打开，`.musicxml` 支持 Dorico / Sibelius / Finale |
| **在 FL Studio 里看钢琴卷帘、扒谱、换自己的音源** | 下方 [FLP 表格](#fl-studio-工程与-midi-下载) 的 **卷帘 FLP 整包（`Nacre_MIDI.zip`）** | **完整解压到同一文件夹**后，双击打开 `Nacre_MIDI.flp`（自带预听 WAV，无需装插件） |
| **直接听/混接近成品音色的多轨工程** | [带制作音色分轨 FLP](#流行摇滚与乐队向chilichill崩坏星穹铁道)（目前含《啊！美丽卡洛》《衡山路宛平路》） | 完整解压到独立文件夹，打开 `*_Band.flp` 听混音，或 `*_Edit.flp` 对照谱轨改谱 |
| **导入 Cubase / Logic / Ableton / Studio One** | 对应作品的 **MIDI（`.mid`）** | 直接拖入任意宿主或制谱软件 |

---

## 五线谱总谱下载

全部 5 首 HOYO-MiX 管弦 / 民乐作品均提供**实音记谱（Concert Pitch）A3 五线谱**，已通过 MusicXML 4.0 Schema 校验与逐音高回读核验。
- **看谱/打印推荐**：优先点 **演奏版 PDF**（隐藏空行、含排练路标与书签，点击可直接在线翻页预览，右上角下载保存）。
- **一次全拿走**：点最右侧 **一键谱包 ZIP**，内含演奏版 PDF + MuseScore 4 (`.mscz`) + MusicXML 4.0 + 合排速查 PDF。

| 作品 | 编制 / 规模 | 演奏版 PDF（推荐） | 全编总谱 PDF | 合排速查 | 可编辑制谱工程 | 一键打包 | 2K 读谱视频 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [**花与剑的轮舞**](examples/Rondeau/) `r22` | 苑迪萌 · 49 声部 / 29 页 | [预览 / 下载](examples/Rondeau/Score/Rondeau_Performance_Score.pdf) | [全编 PDF](examples/Rondeau/Score/Rondeau_Full_Score.pdf) | [速查 PDF](examples/Rondeau/Score/Rondeau_Rehearsal_Guide.pdf) | [MuseScore](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Score/Rondeau_Performance_Score.mscz) · [MusicXML](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Score/Rondeau_Performance_Score.musicxml) | [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Score/Rondeau_Performance_Pack.zip) | [2K 视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Rondeau_r22_Performance_Score_2K.mp4) |
| [**枫丹 Fontaine**](examples/Fontaine/) `v12` | 苑迪萌 · 42 声部 / 28 页 | [预览 / 下载](examples/Fontaine/Score/Fontaine_Performance_Score.pdf) | [全编 PDF](examples/Fontaine/Score/Fontaine_Full_Score.pdf) | [速查 PDF](examples/Fontaine/Score/Fontaine_Rehearsal_Guide.pdf) | [MuseScore](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Score/Fontaine_Performance_Score.mscz) · [MusicXML](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Score/Fontaine_Performance_Score.musicxml) | [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Score/Fontaine_Performance_Pack.zip) | [2K 视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Fontaine_v12_Performance_Score_2K.mp4) |
| [**纳塔 Natlan**](examples/Natlan/) `v3` | 苑迪萌 · 55 声部 / 34 页 | [预览 / 下载](examples/Natlan/Score/Natlan_Performance_Score.pdf) | [全编 PDF](examples/Natlan/Score/Natlan_Full_Score.pdf) | [速查 PDF](examples/Natlan/Score/Natlan_Rehearsal_Guide.pdf) | [MuseScore](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Score/Natlan_Performance_Score.mscz) · [MusicXML](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Score/Natlan_Performance_Score.musicxml) | [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Score/Natlan_Performance_Pack.zip) | — |
| [**须弥 Sumeru**](examples/Sumeru/) `v2.7` | 陈致逸 · 59 声部 / 32 页 | [预览 / 下载](examples/Sumeru/Score/Sumeru_Performance_Score.pdf) | [全编 PDF](examples/Sumeru/Score/Sumeru_Full_Score.pdf) | [速查 PDF](examples/Sumeru/Score/Sumeru_Rehearsal_Guide.pdf) | [MuseScore](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Score/Sumeru_Performance_Score.mscz) · [MusicXML](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Score/Sumeru_Performance_Score.musicxml) | [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Score/Sumeru_Performance_Pack.zip) | — |
| [**璃月 Liyue**](examples/Liyue/) `v5.1` | 陈致逸 · 51 声部 / 33 页 | [预览 / 下载](examples/Liyue/Score/Liyue_Performance_Score.pdf) | [全编 PDF](examples/Liyue/Score/Liyue_Full_Score.pdf) | [速查 PDF](examples/Liyue/Score/Liyue_Rehearsal_Guide.pdf) | [MuseScore](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Score/Liyue_Performance_Score.mscz) · [MusicXML](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Score/Liyue_Performance_Score.musicxml) | [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Score/Liyue_Performance_Pack.zip) | — |

> 需要全编总谱（未隐藏空行）的 `.mscz` / `.musicxml` 文件，可点每首作品名称进入对应目录查看。

---

## FL Studio 工程与 MIDI 下载

> **打开 FLP 前必看（3 步）：**
> 1. 下载 ZIP 后请**完整解压到同一文件夹**，不要在压缩包预览窗口里直接双击 `.flp`（配套 WAV 必须和 `.flp` 在一起）。
> 2. 用 **FL Studio 20 及以上版本** 打开里面的 `Nacre_MIDI.flp`（分轨包请打开 `*_Band.flp` 或 `*_Edit.flp`）。
> 3. **关于音色**：轻量卷帘包内置按根音生成的合成预听 WAV，方便快速听音高、看卷帘和替换成你自己的音源；正式重演使用的多力度采样库与第三方插件需自行配置。

### 流行摇滚与乐队向（ChiliChill、崩坏：星穹铁道）

| 作品 | 轨数 / 音符 | 带制作音色分轨 FLP（听混音推荐） | 轻量卷帘 FLP（改谱推荐） | MIDI 直下 | 说明与源工程 |
| --- | ---: | --- | --- | --- | --- |
| [**啊！美丽卡洛**](examples/Carlo/)<br>ChiliChill | 28 轨 / 6,110 音 | [**30 分轨 FLP 包**](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Carlo_Band.zip) | [**卷帘整包 ZIP**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/FL-Studio/Nacre_MIDI.zip) | [同步](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/Carlo_Sync.mid) · [网格](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/Carlo_Grid.mid) | [工程说明](examples/Carlo/) · [.nacre](projects/啊！美丽卡洛%20·%20原曲还原版.nacre) |
| [**衡山路宛平路**](examples/Hengshan/)<br>ChiliChill · 音色重制版 | 38 轨 / 5,586 音 | [**29 分轨 FLP 包**](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Hengshan_Band.zip)<br>[Pluck 演奏音色](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Pluck.zip) | [**卷帘整包 ZIP**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Nacre_MIDI.zip) | [同步](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/Hengshan_Sync.mid) · [网格](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/Hengshan_Grid.mid) | [工程说明](examples/Hengshan/) · [.nacre](projects/衡山路宛平路%20·%20音色重制版.nacre) |
| [**希望有羽毛和翅膀**](examples/HopeFeathers/)<br>崩坏：星穹铁道 · v10 | 34 轨 / 9,287 音 | — | [**卷帘整包 ZIP**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/FL-Studio/Nacre_MIDI.zip) | [伴奏](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/HopeFeathers_Backing.mid) · [主旋律](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/HopeFeathers_Lead.mid) | [v10 说明](examples/HopeFeathers/) · [.nacre](projects/希望有羽毛和翅膀%20·%20独立重演_v10.nacre) |

> 两份分轨 FLP 包均已移除原唱和人声效果轨，包内同时含分轨混音（`*_Band.flp`）与带静音谱轨的可编辑工程（`*_Edit.flp`），校验值见 [SHA256SUMS.txt](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/SHA256SUMS.txt)。

### 交响管弦与民乐向（原神 HOYO-MiX）

| 作品 | 轨数 / 音符 | 轻量卷帘 FLP（开箱即用，推荐） | Nacre Live 插件版 FLP（进阶） | MIDI 直下 | 说明与源工程 |
| --- | ---: | --- | --- | --- | --- |
| [**花与剑的轮舞**](examples/Rondeau/) `r22` | 96 轨 / 9,333 音 | [**卷帘整包（96 WAV）**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_MIDI.zip) | [54 轨插件版](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_Live.zip) | [下载 MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Rondeau.mid) | [工程说明](examples/Rondeau/) · [.nacre](projects/花与剑的轮舞%20·%20r22.nacre) |
| [**枫丹 Fontaine**](examples/Fontaine/) `v12` | 63 轨 / 8,309 音 | [**卷帘整包（63 WAV）**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_MIDI.zip) | [32 轨插件版](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_Live.zip) | [下载 MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Fontaine.mid) | [工程说明](examples/Fontaine/) · [.nacre](projects/枫丹%20·%20第十二版.nacre) |
| [**纳塔 Natlan**](examples/Natlan/) `v3` | 76 轨 / 7,568 音 | [**卷帘整包（76 WAV）**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_MIDI.zip) | [31 轨插件版](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_Live.zip) | [下载 MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Natlan.mid) | [工程说明](examples/Natlan/) · [.nacre](projects/纳塔%20Natlan%20·%20v3.nacre) |
| [**须弥 Sumeru**](examples/Sumeru/) `v2.7` | 61 轨 / 7,339 音 | [**卷帘整包（61 WAV）**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_MIDI.zip) | [55 轨插件版](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_Live.zip) | [下载 MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Sumeru.mid) | [工程说明](examples/Sumeru/) · [.nacre](projects/须弥%20Sumeru%20·%20v2.7.nacre) |
| [**璃月 Liyue**](examples/Liyue/) `v5.1` | 67 轨 / 9,273 音 | [**卷帘整包（67 WAV）**](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_MIDI.zip) | [30 轨插件版](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_Live.zip) | [下载 MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Liyue.mid) | [工程说明](examples/Liyue/) · [.nacre](projects/璃月%20Liyue%20v5.1.nacre) |

- **插件版提示**：`Nacre Live 插件版` 依赖 [Nacre Live 乐器](live/README.md)。如果你还没有装插件，请直接下载左侧的 **轻量卷帘 FLP**。
- **原创示范工程**：仓库还包含两份原创 Nacre 工程 [潮汐邮局](projects/潮汐邮局.nacre) 与 [潮汐邮局 · 音乐会版](projects/潮汐邮局%20·%20音乐会版.nacre)，编曲代码可对照 [主题写作](tools/tide.py) 与 [乐队展开](tools/concert.py)。
- **版权与版本说明**：《啊！美丽卡洛》《衡山路宛平路》为 ChiliChill 作品的非官方器乐重演；其余六首为 HOYO-MiX 作品的非官方听写与重演（《花与剑的轮舞》《枫丹》《纳塔》作曲苑迪萌，《须弥》《璃月》作曲陈致逸，《希望有羽毛和翅膀》出自《崩坏：星穹铁道》）。工程中的音符、八度、音色与演奏法含听写判断；本仓库不含原曲录音、分离人声或第三方改编谱。

---

## 本地运行

如果你想打开 `.nacre` 源工程、使用钢琴卷帘或自行导出音频 / FLP，可在 Windows x64 + Python 3.12 环境下从源码运行：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m tools.browser
```

浏览器会自动打开本地工作站（以后也可直接双击 `Nacre.cmd`）。左上角工程菜单选择作品，空格播放/暂停，双击片段进入钢琴卷帘，`Ctrl+E` 导出；关闭服务请回到命令行窗口按 `Ctrl+C`。

首次运行无需先下载音源库：缺少录音的音色会显示为合成预览，缺少外部混响时自动回退到合成空间；未安装 MusicRNN 权重时可正常打开、播放、编辑与导出已有工程（仅旋律生成功能需另装模型）。

![Nacre 混音器与编曲窗口](docs/mixer.png)

## 仓库结构

| 目录 | 主要内容 |
| --- | --- |
| [engine](engine/) | 工程格式、演奏法、音色分区、MIDI、FLP、混响与音频渲染 |
| [studio](studio/) | 编曲时间线、钢琴卷帘、混音器与浏览器播放 |
| [desktop](desktop/) | Windows WebView2 桌面壳源码 |
| [live](live/) | VST3 乐器、面板、音色库构建和预设工具 |
| [projects](projects/) 与 [examples](examples/) | Nacre 源工程、五线谱、MIDI、FLP 下载包和 [归档校验清单](examples/archives.json) |
| [tools](tools/) | 启动、构建、音源整理与原创编曲脚本 |

## 核验与文档

安装依赖后可运行 `.\.venv\Scripts\python.exe -m pytest -q`，默认测试覆盖无音源启动、试听、MIDI 和卷帘 ZIP 的解析与音符回读。FLP 以 FL Studio 20 的结构为目标，回读测试无法代替各版本 FL Studio 中的实际加载与试听。

[运行与素材说明](docs/Setup.md) · [工程交换和版本限制](docs/FL-Studio.md)
