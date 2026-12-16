# ChiliChill《啊！美丽卡洛》

原曲还原版的器乐重演。108 BPM，4/4 拍，28 条音符轨，6,110 个音符。

[下载可编辑 FLP 整包](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Carlo/FL-Studio/Nacre_MIDI.zip) · [Nacre 源工程](../../projects/啊！美丽卡洛%20·%20原曲还原版.nacre) · [同步 MIDI](Carlo_Sync.mid) · [网格 MIDI](Carlo_Grid.mid)

使用 FL Studio 改谱时，请完整解压并打开 `Nacre_MIDI.flp`。363 个音符 Pattern 共用 28 份合成预听 WAV，时间轴与同步 MIDI 对齐。保留同目录下的 `Nacre.source.nacre` 便于导回 Nacre。

## 分轨工程

[下载 30 条器乐与空间分轨、两份 FLP 和完整谱面](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/Carlo_Band.zip) · [SHA-256](https://github.com/Liyang1145/Nacre/releases/download/chili-replays-v1/SHA256SUMS.txt)

把 ZIP 完整解压到单独的文件夹。保持各音频轨原电平，关闭自动拉伸与额外母带处理。

| 打开文件 | 用途 |
| --- | --- |
| `Carlo_Band.flp` | 从零秒开始听 30 条已渲染的器乐分轨，可直接调整混音 |
| `Carlo_Edit.flp` | 同一组音频，下方附 28 条可编辑的谱轨，默认静音，时间轴对应 Sync MIDI |

想用自己的乐器重奏时，请先给谱轨指定音源，解除通道和片段静音，并把对应音频轨静音。编辑音符不会自动更新已经渲染的音频。两份 FLP 共用同一组音频。包内分轨表列出文件和声部。

## 音频与小节怎么对齐

同步版的前奏正拍在 0.133333 秒。网格版将它放到第 1 小节第 1 拍。将网格 MIDI 与零秒开始的伴奏叠放时，整体后移约 133 毫秒。吉他等带弯音的音轨按正负 4 个半音读取。

高音滑奏由口哨音色代奏，部分闷弦与打击是听写判断。原唱及其空间轨均未收录。

## 导入须知

两份 MIDI 都保留节拍、音高、力度、时值和弯音。跨轨通道可能使用同一个编号，若宿主忽略 MIDI Port，请分轨指定乐器。MIDI 60 的八度显示随软件设置而异。

本项目为非官方听写重演，原作归 ChiliChill 及相应权利人。已做逐轨比对和文件回读，未在 FL Studio 图形界面逐包试播。
