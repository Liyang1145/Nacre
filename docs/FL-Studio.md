# 在 FL Studio 中编辑 Nacre 谱面

在[下载表](../README.md#fl-studio-工程与-midi-下载)选作品。先确认文件夹路径，同名的 Live 压缩包有两代。每份 ZIP 单独完整解压，保留旁边的 `Nacre.source.nacre` 作为导回 Nacre 的快照。

| 下载路径 | 打开文件 | 改音符后会发生什么 |
| --- | --- | --- |
| `FL-Studio/v2/Nacre_Live.zip` | `Nacre_Live.flp` | 100% MIDI + VST3，每通道一个 Nacre Live，零 WAV。安装并正确加载后，插件按卷帘重新演奏 |
| `FL-Studio/Nacre_MIDI.zip` | `Nacre_MIDI.flp` | 纯钢琴卷帘 MIDI 扒谱骨架（不含真实多力度音源）。每通道一个合成单音 WAV 随音高移调，仅核对音高和节拍 |
| `FL-Studio/Nacre_Live.zip` | `Nacre_Live.flp` | 旧混合版，只有[部分通道](../live/README.md#通道核对)由插件演奏，其余使用单音 WAV |

**以上包都没有整轨音频。** [Band 分轨](../README.md#已渲染的音频分轨)另供学混音，发声的是已渲染音频，即使在 `*_Edit.flp` 中改了静音的谱轨也不会重新演奏。需要独立标准 MIDI 时，请下载作品目录的 `.mid`。

## 改谱和换音源

1. 使用 v2 前先按[插件构建说明](../live/README.md)安装插件和音色库。仅下载 ZIP 不会安装插件。先看 `bank.json` 的 `preview_slots`。若有合成预览，请参照[素材表](Soundbanks-and-Plugins.md)排查缺项。
2. 在 Playlist 选择乐器 Pattern，打开 Piano Roll。单独播放一轨，改一个音，确认实际发声的通道、音高和节拍。看见插件名称不代表实录已加载。合成预览、只含一个力度层的音色和真实多力度采样听起来会有明显差异。
3. 做自己的编曲时可以用已获许可的 Kontakt、Keyscape、Ample Guitar 等替换发声通道。替换后核对八度、鼓键位、弯音范围、表情和音量。FLP 未打包源宿主的全部演奏逻辑、混响、插入效果或母带链。每次另存为副本。

## 本地导出与写回

Nacre 的导出菜单可生成标准 MIDI 和 FLP。生成新 FLP 需要自备 FL Studio 20 的单 Sampler 空白模板。可设置 `NACRE_FL_HOME` 指向安装根目录，或在启动前指定模板文件。

```powershell
$env:NACRE_FL_TEMPLATE = 'E:\MyTemplates\Empty.flp'
.\.venv\Scripts\python.exe -m tools.browser
```

源工程包含外部音频、第三方 VST 或库里没有的音色时，普通导出**不保证全插件**。未覆盖的音色可能写成预听 WAV，外部 VST 需要重新指定。分享前应检查采样来源和许可。仓库 v2 包通过[专用转换工具](../tools/build_live_examples.py)逐通道匹配现有卷帘，任何缺失的槽位都会阻止生成。

导回时优先使用保留快照的 ZIP。保留工程关联和本机缓存，可以用“写回 FLP 副本”更新可识别的音符。两个程序通过文件交换。替换插件、重排通道、复制 Pattern 或增加自动化后，请先验证短段再继续。FL Studio 20 是目标文件结构，其他版本兼容性及逐曲 GUI 另存尚未验证。

[归档与 SHA-256](../examples/archives.json)记录 Channel Rack 通道、音符 Pattern 数、音符事件和控制事件。控制事件包括速度等数据，不计作音符或乐器通道。核对工具会展开播放列表，检查插件类 ID、状态与源音色编号。详见[解析代码](../engine/fl_bridge.py)和[回读测试](../tests/portable/test_release.py)。
