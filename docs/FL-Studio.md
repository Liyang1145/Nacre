# 在 Nacre 与 FL Studio 之间接力改谱

## 第一次打开

1. [下载《花与剑的轮舞》FLP 整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Rondeau/FL-Studio/Nacre_MIDI.zip)，或在 [作品表](../README.md#作品工程) 选择另一首。
2. 用 FL Studio 打开 ZIP。如果选择解压，请完整解到一个目录，保持所有文件名不变。打开 `Nacre_MIDI.flp`。
3. 在 Playlist 中选择对应乐器的 Pattern，打开钢琴卷帘进行编辑。第一个小节用于预备。《花与剑的轮舞》从工程第 50 小节开始的四小节可查看两轨小提琴连续跑动。
4. 另存工作副本。需要带回 Nacre 时使用导入功能，优先用保留工程快照的 ZIP。首次交换后请核对提示里的声部、音符和速度。

| 包内文件 | 用途 |
| --- | --- |
| `Nacre_MIDI.flp` | 轨道、Pattern、钢琴卷帘、速度及控制事件 |
| `NM_*.wav` | 每轨独立的合成预听采样。请按声部换成自己的音源 |
| `Nacre.source.nacre` | Nacre 项目快照，用于恢复音色标识、轨道对应和表情数据 |

`Nacre_Live.zip` 使用 [Nacre Live](../live/README.md) 的插件实例，余下轨道使用合成预听。须弥的 Live 包所有通道均由插件发声，所以该包没有 WAV。两种 ZIP 均为音符可编辑的工程。标准 MIDI 另列在各作品目录。

## 从 Nacre 导出

Ctrl+E 可导出 MIDI、FL 可编辑工程或 Live 工程。直接读写 MIDI 以及解析已有 FLP 可以在未安装 FL 的机器上使用。生成新的 FLP 需要自己安装的 FL Studio 20 的单通道空白工程。源码没有附带厂商模板、安装程序或插件。

在默认安装位置没有识别到模板时，可在打开 Nacre 前指定路径。

```powershell
$env:NACRE_FL_TEMPLATE = 'E:\MyTemplates\Empty.flp'
.\.venv\Scripts\python.exe -m tools.browser
```

也可用 `NACRE_FL_HOME` 指向 FL Studio 安装根目录。模板应只含一个 Sampler，去掉个人说明、音频、外部插件和自定义资源。对新导出的工程再次分享前请检查包内文件。

## 写回与兼容性

导入 FLP 后，保留工程关联和本机缓存，可使用“写回 FLP 副本”更新可识别的音符。改名、复制 Pattern、替换通道或新增自动化后请先验证一段。两个应用间通过工程文件交换，无法实时同步正在运行的窗口。

目标格式为 FL Studio 20，其他版本可能更改内部事件。第三方插件状态、复杂路由和自动化不保证逐项等价。开始混音前建议逐轨独听，再检查主输出。这里的测试比较工程数据，尚未在 FL Studio 图形界面逐个另存验证。

[源代码](../engine/fl_edit.py) · [离线回读测试](../tests/portable/test_release.py) · [包内音符统计与 SHA-256](../examples/archives.json)

