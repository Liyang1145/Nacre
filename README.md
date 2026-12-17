# Nacre

**面向 AI 理解与编曲操作、并专注高水准可视化展示的 Windows 本地音乐宿主；导出的 FLP 工程包方便人类在 FL Studio 中直接继续编辑。** 仓库包含编辑器、音频引擎、桌面壳、Nacre Live 乐器源码，以及八个可以打开的工程。

[下载《花与剑的轮舞》完整 FLP 包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_MIDI.zip) · [其他作品](#作品工程) · [从源码运行](#本地运行) · [FL Studio 交换](docs/FL-Studio.md)

![花与剑的轮舞的小提琴连弓与钢琴卷帘](docs/arrangement.png)

## 作品工程

新增 **ChiliChill 器乐重演**　[啊！美丽卡洛](examples/Carlo/) · [衡山路宛平路](examples/Hengshan/) · [Pluck 演奏音色](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Pluck.zip)

**下载带制作音色的分轨工程**　[啊！美丽卡洛 · 30 分轨](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Carlo_Band.zip) · [衡山路宛平路 · 29 分轨](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Hengshan_Band.zip)。每包包含分轨混音和带静音谱轨的两个 FLP，完整解压后使用。两首均已移除原唱和人声效果轨。

**只想看谱和改音符，可下载表格中的轻量 FLP 整包。** 下载 ZIP 后在 FL 中打开，或将整个包解到同一目录，再打开里面的 `Nacre_MIDI.flp`。每包都有独立的 Pattern、钢琴卷帘、速度与控制事件、Nacre 工程快照和配套 WAV。请把 WAV 与 FLP 放在一起。

| 作品 | 轨数 | 音符 | FLP 整包 | MIDI | 更多 |
| --- | ---: | ---: | --- | --- | --- |
| [啊！美丽卡洛](projects/啊！美丽卡洛%20·%20原曲还原版.nacre) | 28 | 6,110 | [卷帘整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/FL-Studio/Nacre_MIDI.zip) | [同步](examples/Carlo/Carlo_Sync.mid) · [网格](examples/Carlo/Carlo_Grid.mid) | [工程说明](examples/Carlo/) |
| [衡山路宛平路](projects/衡山路宛平路%20·%20音色重制版.nacre) | 38 | 5,586 | [卷帘整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Nacre_MIDI.zip) | [同步](examples/Hengshan/Hengshan_Sync.mid) · [网格](examples/Hengshan/Hengshan_Grid.mid) | [工程说明](examples/Hengshan/) |
| [希望有羽毛和翅膀](projects/希望有羽毛和翅膀%20·%20独立重演_v10.nacre) | 34 | 9,287 | [卷帘整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/HopeFeathers/FL-Studio/Nacre_MIDI.zip) | [伴奏](examples/HopeFeathers/HopeFeathers_Backing.mid) · [主旋律](examples/HopeFeathers/HopeFeathers_Lead.mid) | [v10 返工说明](examples/HopeFeathers/) |
| [花与剑的轮舞](projects/花与剑的轮舞%20·%20r22.nacre) | 96 | 9,333 | [96 个 WAV](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_MIDI.zip) | [下载](examples/Rondeau/Rondeau.mid) | [五线谱总谱](examples/Rondeau/) · [2K 谱面视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Rondeau_r22_Performance_Score_2K.mp4) · [54 轨插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_Live.zip) |
| [枫丹 Fontaine](projects/枫丹%20·%20第十二版.nacre) | 63 | 8,309 | [63 个 WAV](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_MIDI.zip) | [下载](examples/Fontaine/Fontaine.mid) | [五线谱总谱](examples/Fontaine/) · [2K 谱面视频](https://github.com/Liyang1145/Nacre/releases/download/score-videos-v1/Fontaine_v12_Performance_Score_2K.mp4) · [32 轨插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Fontaine/FL-Studio/Nacre_Live.zip) |
| [纳塔 Natlan](projects/纳塔%20Natlan%20·%20v3.nacre) | 76 | 7,568 | [76 个 WAV](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_MIDI.zip) | [下载](examples/Natlan/Natlan.mid) | [五线谱总谱](examples/Natlan/) · [31 轨插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_Live.zip) |
| [须弥 Sumeru](projects/须弥%20Sumeru%20·%20v2.7.nacre) | 61 | 7,339 | [61 个 WAV](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_MIDI.zip) | [下载](examples/Sumeru/Sumeru.mid) | [五线谱总谱](examples/Sumeru/) · [55 轨插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Sumeru/FL-Studio/Nacre_Live.zip) |
| [璃月 Liyue](projects/璃月%20Liyue%20v5.1.nacre) | 67 | 9,273 | [67 个 WAV](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_MIDI.zip) | [下载](examples/Liyue/Liyue.mid) | [五线谱总谱](examples/Liyue/) · [30 轨插件](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Liyue/FL-Studio/Nacre_Live.zip) |

- **音色**　整包每轨附一个按根音生成的合成预听音色，便于听音高、节奏和检查配器。正式重演使用的多力度采样库、空间响应和第三方插件需自行配置。两种播放效果有明显差别。
- **Live**　选配工程依赖 [Nacre Live 乐器](live/README.md)。尚未装插件时先用左侧的 FLP 整包。
- **创作示例**　[潮汐邮局](projects/潮汐邮局.nacre) 和 [音乐会版](projects/潮汐邮局%20·%20音乐会版.nacre) 是两份原创工程，编曲过程可对照 [主题写作](tools/tide.py) 和 [乐队展开](tools/concert.py)。
- **版本**　《啊！美丽卡洛》和《衡山路宛平路》为 ChiliChill 作品的器乐重演。另四首为 HOYO-MiX 作品的非官方听写与重演。《花与剑的轮舞》《枫丹》作曲苑迪萌，《须弥》《璃月》作曲陈致逸。工程中的音符、八度、音色与演奏法含听写判断。仓库不含原曲录音、分离声部或第三方改编谱。

## 本地运行

推荐 Windows x64、Python 3.12。下载或克隆源码，在项目根目录打开 PowerShell。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m tools.browser
```

浏览器会打开本地工作站。以后也可双击 `Nacre.cmd`。用左上角工程菜单选择作品，空格播放或暂停，双击片段进入钢琴卷帘，Ctrl+E 导出。关闭服务请回到启动窗口按 Ctrl+C。

首次运行无需先下载音源库。缺少录音的音色会显示为合成预览，缺少外部混响时使用合成空间。缺少 MusicRNN 权重时，可打开、播放、编辑和导出已有工程，生成旋律功能需要另装模型。

![Nacre 混音器与编曲窗口](docs/mixer.png)

## 仓库结构

| 目录 | 主要内容 |
| --- | --- |
| [engine](engine/) | 工程格式、演奏法、音色分区、MIDI、FLP、混响与音频渲染 |
| [studio](studio/) | 编曲时间线、钢琴卷帘、混音器与浏览器播放 |
| [desktop](desktop/) | Windows WebView2 桌面壳源码 |
| [live](live/) | VST3 乐器、面板、音色库构建和预设工具 |
| [projects](projects/) 与 [examples](examples/) | Nacre 源工程、MIDI、FLP 下载包和 [归档校验清单](examples/archives.json) |
| [tools](tools/) | 启动、构建、音源整理与原创编曲脚本 |

## 核验

在安装依赖后运行 `.\.venv\Scripts\python.exe -m pytest -q`。默认测试覆盖无音源启动、试听、MIDI 和九个卷帘 ZIP 的解析与音符回读。其他测试使用制作环境中的音色库或插件。FLP 以 FL Studio 20 的结构为目标，回读测试无法代替各版本 FL Studio 中的实际加载与试听。

[运行与素材说明](docs/Setup.md) · [工程交换和版本限制](docs/FL-Studio.md)

