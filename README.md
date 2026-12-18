# Nacre

Nacre 是 Windows 本地音乐宿主，可用 Python 或 AI 辅助编曲、编辑钢琴卷帘、展示工程并导出 MIDI 和 FLP。以下作品是非官方听写，含代奏和听辨判断，不能保证每个音符、奏法或音色与原曲一致。

> [!IMPORTANT]
> **致歉与修复声明（2026-12-18）**
>
> 向下载和关注本仓库的朋友诚恳致歉：
> 1. 此前部分公开 FL Studio 工程说明不够清晰，容易让人误以为解压即可直接获得与成品一致的 100% 可编辑音色——实际上旧版里混有单音占位 WAV 骨架、半插件混合包以及改 MIDI 不会更新音频的纯分轨包；
> 2. 同时，当前多首高还原成品音频仍由本机 Python 离线 DSP 渲染，与 FL Studio 原生混音链存在跨引擎差异（不是 100% 同源无差），部分早期曲目的听写与音色配置也尚未同步到最新修正版。
>
> **我们会彻底修好这个问题：**
> - 后续新工程与翻修将逐步切换为 **FL Studio 原生实时插件同源架构**（100% 纯 MIDI + 合法开源/免费 VST3 + 开源音色库，零预渲染 WAV 糊弄），让打开 `.flp` 直接听到的声音与最终成品真正一致；
> - 正在整理并计划公开发布 100% 可合法再分发的开源音色包、完整混音链与最新版曲目听写，并坚持把每份下载包的真实能力边界写清楚，绝不误导大家。

**下载前请分清三类文件。**

- **`FL-Studio/v2/Nacre_Live.zip` 是 100% MIDI + VST3 插件的实时工程。** 每个音符通道均由 Nacre Live 接收，零预渲染音频分轨、零占位 WAV。百分比仅指通道接法，音色与混音还需要自己配置。**旧路径 `FL-Studio/Nacre_Live.zip` 是插件与单音 WAV 混合包。**
- **`Nacre_MIDI.zip` 是纯钢琴卷帘 MIDI 扒谱骨架（不含真实多力度音源）。** 包里附带的是单音占位预览 WAV，仅方便没装插件时核对音高和节拍，听起来远不如成品。想要真正好听且可编辑的音色，请在 FL Studio 里换成你自己的乐器插件（Kontakt / Keyscape / Ample Guitar 等），或使用本地 Nacre Live 插件方案。
- **`Carlo_Band.zip` 和 `Hengshan_Band.zip` 仅供听分轨或学混音。** 发声的是已渲染音频，修改 MIDI 不会更新声音。下载链接只放在[页末](#已渲染的音频分轨)。

受第三方许可和体积限制，仓库不含第三方商业采样、实录音色库、构建后的插件或混音链。请按[音色库与插件来源指南](docs/Soundbanks-and-Plugins.md)获取所需免费采样及可选免费 VST3，再按[本地构建说明](live/README.md)生成 `Nacre Live.vst3` 和相邻音色库。当前 [Releases](https://github.com/Liyang1145/Nacre/releases) 未提供插件二进制。缺少实录时，Live 建库会为相应槽位生成合成预览。

[FL Studio 工程与 MIDI 下载](#fl-studio-工程与-midi-下载) · [五线谱总谱下载](#五线谱总谱下载) · [本地运行](#本地运行) · [FLP 交换说明](docs/FL-Studio.md)

![花与剑的轮舞的编曲与钢琴卷帘](docs/arrangement.png)

## FL Studio 工程与 MIDI 下载

> **要 100% MIDI + 插件、零 WAV，请选 v2 全插件并先安装本地 Live 和音色库。** 这只保证音符驱动插件。缺少对应录音会听到合成预览，[音色来源和缺项检查](docs/Soundbanks-and-Plugins.md)列出了配置条件。
> **卷帘骨架是纯钢琴卷帘 MIDI 扒谱骨架（不含真实多力度音源）。** 每通道只有一个单音占位 WAV，仅核对音高与节拍，制作时请换乐器。Band 音频分轨不能跟随改谱。

完整解压到各自的文件夹。v2 打开 `Nacre_Live.flp`，骨架打开 `Nacre_MIDI.flp`。表中数字为 FLP 的乐器通道数和音符数。v2 的插件数等于通道数，骨架的单音 WAV 数等于通道数。点击作品名可查看代奏、版本与局限。

| 作品 | 实时工程 | 通道 | 音符 | 单音占位 | 标准 MIDI | Nacre |
| --- | --- | --- | --- | --- | --- | --- |
| [希望有羽毛和翅膀](examples/HopeFeathers/) v10 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/FL-Studio/v2/Nacre_Live.zip) | 34 | 9,287 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/FL-Studio/Nacre_MIDI.zip) | [伴奏](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/HopeFeathers_Backing.mid) · [含主旋律全曲](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/HopeFeathers_Lead.mid) | [源工程](projects/希望有羽毛和翅膀%20·%20独立重演_v10.nacre) |
| [啊！美丽卡洛](examples/Carlo/) | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/FL-Studio/v2/Nacre_Live.zip) | 28 | 6,110 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/FL-Studio/Nacre_MIDI.zip) | [网格](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/Carlo_Grid.mid) · [同步](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/Carlo_Sync.mid) | [源工程](projects/啊！美丽卡洛%20·%20原曲还原版.nacre) |
| [衡山路宛平路](examples/Hengshan/) | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/v2/Nacre_Live.zip) | 38 | 5,586 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Nacre_MIDI.zip) | [网格](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/Hengshan_Grid.mid) · [同步](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/Hengshan_Sync.mid) | [源工程](projects/衡山路宛平路%20·%20音色重制版.nacre) |
| [花与剑的轮舞](examples/Rondeau/) r22 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/v2/Nacre_Live.zip) | 96 | 9,333 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_MIDI.zip) | [MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Rondeau.mid) | [源工程](projects/花与剑的轮舞%20·%20r22.nacre) |
| [枫丹](examples/Fontaine/) v12 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/v2/Nacre_Live.zip) | 63 | 8,309 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_MIDI.zip) | [MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Fontaine.mid) | [源工程](projects/枫丹%20·%20第十二版.nacre) |
| [纳塔](examples/Natlan/) v3 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/v2/Nacre_Live.zip) | 76 | 7,568 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_MIDI.zip) | [MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Natlan.mid) | [源工程](projects/纳塔%20Natlan%20·%20v3.nacre) |
| [须弥](examples/Sumeru/) v2.7 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/v2/Nacre_Live.zip) | 61 | 7,339 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_MIDI.zip) | [MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Sumeru.mid) | [源工程](projects/须弥%20Sumeru%20·%20v2.7.nacre) |
| [璃月](examples/Liyue/) v5.1 | [v2 全插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/v2/Nacre_Live.zip) | 67 | 9,273 | [卷帘骨架](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_MIDI.zip) | [MIDI](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Liyue.mid) | [源工程](projects/璃月%20Liyue%20v5.1.nacre) |

《希望有羽毛和翅膀》的 v2 仅更新插件接法，听写仍为早期 v10。两首 ChiliChill 作品及这份 v10 的电吉他、贝斯等轨有古典吉他或低音提琴代奏。插件版不包含原制作的吉他音箱、效果链或人声。

<details>
<summary>旧 Live 混合包，仅用于原工程兼容</summary>

下表两列相加为乐器通道总数。WAV 是由卷帘触发的单音占位采样。旧包不满足全插件要求。

| 作品 | 旧版 | Live 插件 | 单音 WAV |
| --- | --- | --- | --- |
| [花与剑的轮舞](examples/Rondeau/) r22 | [旧混合包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_Live.zip) | 54 | 42 |
| [枫丹](examples/Fontaine/) v12 | [旧混合包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_Live.zip) | 32 | 31 |
| [纳塔](examples/Natlan/) v3 | [旧混合包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_Live.zip) | 31 | 45 |
| [须弥](examples/Sumeru/) v2.7 | [旧混合包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_Live.zip) | 55 | 6 |
| [璃月](examples/Liyue/) v5.1 | [旧混合包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_Live.zip) | 30 | 37 |

</details>

## 五线谱总谱下载

演奏谱包内有演奏版 PDF、MuseScore 工程、MusicXML 和合排速查 PDF。点击作品名还可下载全编制谱文件。声部数取 MusicXML 的 part 数，页数取演奏版 PDF。

| 作品 | 声部 | 页数 | 演奏 PDF | 全编 PDF | 合排 | 制谱与 PDF | 读谱视频 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [花与剑的轮舞](examples/Rondeau/) r22 | 49 | 29 | [演奏版](examples/Rondeau/Score/Rondeau_Performance_Score.pdf) | [全编](examples/Rondeau/Score/Rondeau_Full_Score.pdf) | [速查](examples/Rondeau/Score/Rondeau_Rehearsal_Guide.pdf) | [谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/Score/Rondeau_Performance_Pack.zip) | [视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Rondeau_r22_Performance_Score_2K.mp4) |
| [枫丹](examples/Fontaine/) v12 | 42 | 28 | [演奏版](examples/Fontaine/Score/Fontaine_Performance_Score.pdf) | [全编](examples/Fontaine/Score/Fontaine_Full_Score.pdf) | [速查](examples/Fontaine/Score/Fontaine_Rehearsal_Guide.pdf) | [谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/Score/Fontaine_Performance_Pack.zip) | [视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Fontaine_v12_Performance_Score_2K.mp4) |
| [纳塔](examples/Natlan/) v3 | 55 | 34 | [演奏版](examples/Natlan/Score/Natlan_Performance_Score.pdf) | [全编](examples/Natlan/Score/Natlan_Full_Score.pdf) | [速查](examples/Natlan/Score/Natlan_Rehearsal_Guide.pdf) | [谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Score/Natlan_Performance_Pack.zip) | — |
| [须弥](examples/Sumeru/) v2.7 | 59 | 32 | [演奏版](examples/Sumeru/Score/Sumeru_Performance_Score.pdf) | [全编](examples/Sumeru/Score/Sumeru_Full_Score.pdf) | [速查](examples/Sumeru/Score/Sumeru_Rehearsal_Guide.pdf) | [谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/Score/Sumeru_Performance_Pack.zip) | — |
| [璃月](examples/Liyue/) v5.1 | 51 | 33 | [演奏版](examples/Liyue/Score/Liyue_Performance_Score.pdf) | [全编](examples/Liyue/Score/Liyue_Full_Score.pdf) | [速查](examples/Liyue/Score/Liyue_Rehearsal_Guide.pdf) | [谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/Score/Liyue_Performance_Pack.zip) | — |

## 本地运行

在 Windows x64 和 Python 3.12 下从仓库根目录运行以下命令。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -B tools\check_soundbanks.py
.\.venv\Scripts\python.exe -m tools.browser
```

项目菜单可打开 [Nacre 工程](projects/)，双击片段进入卷帘。缺少录音时宿主使用[程序合成预览](engine/preview.py)。导出新的 FLP 需要本机 FL Studio 模板。详见[安装与素材](docs/Setup.md)和[交换限制](docs/FL-Studio.md)。

[潮汐邮局](projects/潮汐邮局.nacre)与[音乐会版](projects/潮汐邮局%20·%20音乐会版.nacre)为原创示例，可对照[主题写作](tools/tide.py)与[编曲脚本](tools/concert.py)。其余作品原作权利归 ChiliChill、HOYO-MiX 及相应权利人。提供文件不代表已取得再发行或商用许可。

![混音器与编曲窗口](docs/mixer.png)

## 文件核对

可运行 `python -B -m tools.audit_public` 与 `python -B -m pytest -q` 核对[归档清单](examples/archives.json)、谱面和站内链接。回读与插件测试不等于在 FL Studio 图形界面逐首试播。新旧版本请分别解压，避免同名文件覆盖。

## 已渲染的音频分轨

<details>
<summary>🔴 仅用于学混音或听分轨，改 MIDI 不会更新音频</summary>

> [!CAUTION]
> **这是已经渲染定稿的纯音频分轨（仅用于学混音/听分轨，改 MIDI 音符不会改变已渲染的音频，不是 MIDI + 插件可编辑工程）。** 《卡洛》有 30 条 FLAC，《衡山》有 28 条 FLAC 和 1 条 WAV。`*_Band.flp` 播放分轨，`*_Edit.flp` 另列默认静音的谱轨。

[Carlo_Band.zip](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Carlo_Band.zip) · [Hengshan_Band.zip](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Hengshan_Band.zip) · [SHA-256](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/SHA256SUMS.txt)

</details>
