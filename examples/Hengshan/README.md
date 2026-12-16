# ChiliChill《衡山路宛平路》

音色重制版的器乐重演。98 BPM，4/4 拍，38 条音符轨，5,586 个音符。

[下载可编辑 FLP 整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Nacre_MIDI.zip) · [Nacre 源工程](../../projects/衡山路宛平路%20·%20音色重制版.nacre) · [同步 MIDI](Hengshan_Sync.mid) · [网格 MIDI](Hengshan_Grid.mid)

使用 FL Studio 改谱时，请完整解压并打开 `Nacre_MIDI.flp`。324 个音符 Pattern 共用 38 份合成预听 WAV，时间轴与同步 MIDI 对齐。保留同目录下的 `Nacre.source.nacre` 便于导回 Nacre。

## 分轨工程

[下载 29 条器乐与空间分轨、两份 FLP 和完整谱面](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Hengshan_Band.zip) · [SHA-256](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/SHA256SUMS.txt)

把 ZIP 完整解压到单独的文件夹。保持各音频轨原电平，关闭自动拉伸与额外母带处理。

| 打开文件 | 用途 |
| --- | --- |
| `Hengshan_Band.flp` | 从零秒开始听 29 条已渲染的器乐分轨，可直接调整混音 |
| `Hengshan_Edit.flp` | 同一组音频，下方附 38 条可编辑的谱轨，默认静音，时间轴对应 Grid MIDI |

想用自己的乐器重奏时，请先给谱轨指定音源，解除通道和片段静音，并把对应音频轨静音。编辑音符不会自动更新已经渲染的音频。两份 FLP 共用同一组音频。包内分轨表列出文件和声部。

## 音频与小节怎么对齐

同步版的前奏正拍在 0.739 秒。网格版把该拍放在第 2 小节第 1 拍，前四个 Pluck 弱起音从第 1 小节第 4 拍开始。网格 MIDI 与零秒伴奏一起用时，把音频整体后移约 1.710 秒。

**贝司滑音**　在同步版 2:45.161 和 3:27.687 有两处较大的下滑。Nacre 及其卷帘包的弯音范围为正负 4 个半音。两份 MIDI 用正负 12 个半音保留完整贝司曲线，长笛和短笛采用正负 4 个半音。导入后请按通道确认范围。

## Pluck 可演奏音色

[下载 Pluck.zip](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Hengshan/FL-Studio/Pluck.zip)。解压后用 FL Studio 打开 `Pluck_Sampler.flp`，或在支持 SFZ 的采样器中分别加载 Bounce、Lead、Chime。三组共 16 个本项目合成单音，分别对应弱起、主音与上方亮层。两个演示 Pattern 中间留有较长休止，可直接定位到第 35 小节。

## 导入须知

两份 MIDI 都保留节拍、音高、力度、时值和弯音。跨轨通道可能使用同一个编号，若宿主忽略 MIDI Port，请分轨指定乐器。MIDI 60 的八度显示随软件设置而异。

本项目为非官方听写重演，原作归 ChiliChill 及相应权利人。已做逐轨比对和文件回读，未在 FL Studio 图形界面逐包试播。
