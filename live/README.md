# Nacre Live

这是 Windows x64 VST3 采样乐器。请在[作品下载表](../README.md#fl-studio-工程与-midi-下载)选择 **v2 全插件**。这些 FLP 内的钢琴卷帘直接驱动插件，预渲染音频和占位 WAV 均为零。旧版同名 ZIP 仅部分通道使用插件。

**插件、录音和工程分别提供。** 仓库包含源码和槽位映射。[Releases](https://github.com/Liyang1145/Nacre/releases) 当前没有可安装的插件或音色库。旧版二进制无法读取新增槽位。请备份原来的插件、库、清单和工程，在独立目录中使用同一代构建。切勿同时扫描新旧两个同 ID 的插件。

## 准备本地音色库

按[根目录说明](../README.md#本地运行)安装 Python 依赖。先查[音色库与插件来源](../docs/Soundbanks-and-Plugins.md)，在本机准备需要的录音和映射，再从项目根目录运行以下命令。

```powershell
.\.venv\Scripts\python.exe -B tools\check_soundbanks.py
.\.venv\Scripts\python.exe -B live\bank.py
```

- [槽位表](slots.json)固定为 144 个槽位。前 57 个保留旧编号。多个通道可用同一槽位。生成器写入 `live/bin/NacreLive.ncb` 和 `live/bin/bank.json`，拒绝覆盖已有文件。补充采样后先移走旧文件再生成。
- 检查 `bank.json` 的 `preview_slots`，再看各槽位的 `patch`、`preview`、`files`、`key_centers` 和 `velocity_ranges`。**缺录音时仍可建库，但对应槽位只有合成预览。** 即使全部来自录音，有些打击乐仍只有单一样本。不能据此推断每件乐器都有多力度、轮替或完整奏法。
- 音色库按本地素材截取、处理录音。无采样测试生成约 815 MiB 的合成预览库，本机实录测试生成约 2.62 GiB，实际大小随素材变化。仅供在许可范围内使用，分享工程前请勿把该库误打包。

## 构建插件

安装 MinGW-w64 x64 的 `g++.exe`。从 [Steinberg VST3 接口仓库](https://github.com/steinbergmedia/vst3_pluginterfaces)取得头文件，将接口目录命名为 `pluginterfaces`。下面的示例假设存在 `E:\SDK\VST3\pluginterfaces\base\funknown.h`。

```powershell
.\live\build.ps1 -SdkRoot 'E:\SDK\VST3'
Rename-Item -LiteralPath '.\live\bin\Nacre Live.candidate.vst3' -NewName 'Nacre Live.vst3'
```

让 `Nacre Live.vst3` 和 `NacreLive.ncb` 保持相邻。Nacre 导出还读取同目录的 `bank.json`。在 FL Studio 插件管理器中配置扫描，先确认能加载 Nacre Live、选择声部并发声，再打开完整解压后的 `Nacre_Live.flp`。旧状态的 Part 编号可转换，旧宿主工程中直接录制的 Part 自动化需要重新核对。

## 通道核对

每行 v2 的 WAV 通道数都是 0。旧版两列数字分别为插件通道数和由 MIDI 触发的单音 WAV 通道数。下表按 FLP 内容计数，不代表混音器轨道或不同音色数。

| 作品 | v2 插件 | 音符 | 旧版插件 + 单音 WAV |
| --- | --- | --- | --- |
| 希望有羽毛和翅膀 | 34 | 9,287 | 未发布 |
| 啊！美丽卡洛 | 28 | 6,110 | 未发布 |
| 衡山路宛平路 | 38 | 5,586 | 未发布 |
| 花与剑的轮舞 | 96 | 9,333 | 54 + 42 |
| 枫丹 | 63 | 8,309 | 32 + 31 |
| 纳塔 | 76 | 7,568 | 31 + 45 |
| 须弥 | 61 | 7,339 | 55 + 6 |
| 璃月 | 67 | 9,273 | 30 + 37 |

在仓库根目录运行 `python -B -m tools.build_live_examples` 可从已有卷帘包重建或比对 v2 包。运行 `python -B -m tools.audit_public` 核查 FLP、[清单](../examples/archives.json)及文档链接。插件构建和离线文件回读均无法替代 FL Studio 实机加载与听感验收。
