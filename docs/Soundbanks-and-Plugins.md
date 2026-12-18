# 音色库与插件来源指南

这份表区分公开工程的引用、Live 槽位、本地制作素材和仅在制作机发现的资源。公开仓库提供谱面、[程序预览](../engine/preview.py)、[音色映射](../engine/bank.py)、[Live 源码](../live/)和示例内的合成单音。**下表的第三方录音、IR、模型、插件二进制与制作机私有索引均未打包。** 免费下载、开源代码和允许再发布录音是不同的授权问题。请保留相应版本的许可与署名，并在转发采样或建好的库前逐项确认。

## 如何判断自己缺什么

从仓库根目录运行 `python -B tools/check_soundbanks.py`。脚本只用 Python 标准库，读取[检查清单](../tools/soundbanks.json)，检查本地 `library/` 与 `live/bin/` 的非空文件和必要索引，不联网、不加载插件。默认检查宿主和 Live 相关条目及全部 VST3，`--all` 加查可选素材，`--strict` 在有缺项时返回 1。缺项不等于每首都需要。显示“找到标志文件”只证明路径匹配，不能证明授权、调音、采样完整性或能正常加载。

- **只要修改 FLP 音符**，可先用卷帘骨架，下载页的单音占位 WAV 不能代替真实多力度音源。
- **要全插件实时演奏**，选 [v2 工程](../README.md#fl-studio-工程与-midi-下载)，先[构建 Nacre Live](../live/README.md)。FLP 本身仅调用 Nacre Live。ArSonVerb、Dexed 和下列吉他效果器均非这些 FLP 的插件依赖。插件通过相邻的 `NacreLive.ncb` 发声。每次换库后重新建库并核对 `bank.json` 中各槽位的 `preview` 字段。
- **核对原工程**时看 [projects](../projects/) 里每轨的 `instrument`、`inserts` 和 `master.hall`。再对照 [slots.json](../live/slots.json)、[民乐映射](../engine/folk.py)、[补充映射](../engine/concert.py)和[空间处理](../engine/plugins.py)。轨名是编曲意图，例如 v10 电吉他实际可能调用古典吉他。未找到《无中生有》的公开工程、FLP 或逐轨配置，无法确认它用了哪些素材。不能把同机的样本、音箱或商业音效当作它或某个未公开版本的依赖。

下文“希望、卡洛、衡山、轮舞”指《希望有羽毛和翅膀》v10、《啊！美丽卡洛》《衡山路宛平路》《花与剑的轮舞》。其余四首直接用地名。所有路径均相对仓库根目录，表中省略前缀 `library/`，只有 `live/bin/` 例外。表内“手动”指按链接自行获取相应版本，仍可能需要筛选、转换或生成索引。来源无法独立确认时列出项目入口与缺失的证据。

## 管弦、键盘与弹拨

| 原始来源或项目入口 | 用途 | 许可与费用 | 获取方式 | 本地位置 |
| --- | --- | --- | --- | --- |
| [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE) | 八首，合奏弦、独奏管乐、定音鼓等 | 免费，CC0 1.0 | 手动取含根目录 SFZ 与采样的版本 | `vsco/` |
| [Virtual Playing Orchestra 3](https://virtualplaying.com/virtual-playing-orchestra/) | 八首，弦乐组、铜管、木管、钢片琴等，枫丹与纳塔另用合唱 | 免费，混合许可，见下文 | 脚本 A，波形与 Standard SFZ 均要 | `vpo/Virtual-Playing-Orchestra3/` |
| [Iowa MIS 分音](https://theremin.music.uiowa.edu/MIS.html) | 卡洛低音提琴、枫丹与须弥中音长笛、璃月弦乐与小号等 | 免费，校方允许不限项目使用，未标成 CC0 | 脚本 B，保留分类和文件名 | `iowa/` |
| [Iowa MIS 音阶切片](https://theremin.music.uiowa.edu/MIS.html) | 除卡洛外七首，recital 系列独奏木管、圆号与弦乐 | 免费，同上，切片由本地工具生成 | 脚本 C，先下载后切分 | `recitals/` |
| [VCSL 选集](https://github.com/sgossner/VCSL) | 八首，竖琴、Steinway、直笛、颤音琴、玻璃杯与打击 | 免费，CC0 1.0 | 脚本 D，仅下载 colors 选集 | `colors/` |
| [Salamander Grand Piano v3](https://github.com/sfzinstruments/SalamanderGrandPiano) | 希望、璃月、轮舞、枫丹的 holm-c5，Alexander Holm | 免费，CC BY 3.0 | 脚本 E，FLAC 与 Data 映射 | `salamander/` |
| [FreePats Spanish Classical Guitar](https://freepats.zenvoid.org/Guitar/acoustic-guitar.html) | 除枫丹外七首，西班牙古典吉他与减尾尼龙弦，包括电吉他代奏 | 免费，CC0 1.0 | 手动找 2019-06-18 SFZ 版 | `SpanishClassicalGuitar-SFZ-20190618/` |
| [FreePats Button Accordion HN](https://freepats.zenvoid.org/Organ/accordion.html) | 枫丹、轮舞，Jeff Stauffer 录制的手风琴 | 免费，CC0 1.0 | 手动取 2024-03-21 SFZ 版 | `accordion/` |
| [G-Town Church Sampling Project](https://github.com/sfzinstruments/GTownChurchSamplingProject) | 须弥、轮舞，Tobias Marberger 录制的曼陀林 | 免费，CC Sampling Plus 1.0 | 手动取 Mandolin.sfz 与对应 samples | `gtown-mandolin/` |
| [Sonatina Symphonic Orchestra](https://github.com/peastman/sso) | 轮舞，Mattias Westlund 等录制的弓杆击弦 | 免费，CC Sampling Plus 1.0 | 手动筛选 12 条 FLAC，需自行准备 mapping.json 校音表 | `sso-col-legno/` |
| [Nacre 钢片短击](../engine/bank.py) | 轮舞，nacre-bar-clear，另有 felt | 本地自制，未见公开下载与独立许可 | 无随附实录，可改用 VCSL 钟琴 | `nacre-bar/` |

VPO 按各 SFZ 和发行包的 `Documentation/license.htm` 核查。实际分区跨 SSO（Sampling Plus 1.0）、[Mattias Westlund 补录的 VPO 许可说明](https://virtualplaying.com/virtual-playing-orchestra/)（CC BY-SA 3.0）、[No Budget Orchestra](https://github.com/ssj71/No-Budget-Orchestra)（CC BY-SA 4.0）、VSCO、Iowa、[stamperadam](https://freesound.org/people/stamperadam/)（CC0）和 Other。Other 与不同修订的具体文件按随附说明核实。整个 VPO 不能统一标为 CC0。G-Town、SSO 的 [Sampling Plus 1.0](https://creativecommons.org/licenses/sampling+/1.0/) 有单独限制。

## 民乐、民族弹拨和打击

下列部分音色需要本地加工清单。上游原始录音与制作机的切片、音高校正和轮替顺序有区别。没有公开映射生成器的条目，单独下载原库无法复现。

| 原始来源或项目入口 | 用途 | 许可与费用 | 获取方式 | 本地位置 |
| --- | --- | --- | --- | --- |
| [Raikar Sitar](https://github.com/sfzinstruments/Discord-SFZ-GM-Bank/tree/7a9c478fe331f94f246d33332f0adedb25bbbe27/Discord%20GM/Melodic/105-Sitar) | 须弥，Dr. Narayan Bhagawan Raikar 的西塔尔琴 | 免费，CC0 1.0 | 手动取 Str01–26.flac，另需 sources.json | `raikar-sitar/` |
| [fcerim Baglama Notes](https://freesound.org/people/fcerim/packs/40093/) | 须弥，萨兹短拨与应答 | 免费，CC0 1.0 | 手动，原工作流由有损预听转 FLAC，需根音与校正清单 | `fcerim-saz/` |
| [VCSL 直笛加工](https://github.com/sgossner/VCSL) | 须弥，edge-rec 气鸣引子 | 免费，CC0 1.0 | 高音与中音直笛交叠，需另制 sources.json 与 Air 系列 | `edge-recorder/` |
| [VCSL 手鼓](https://github.com/sgossner/VCSL) | 卡洛、衡山、璃月、须弥、纳塔的框鼓，后两首另用达布卡鼓 | 免费，CC0 1.0 | 手动筛选，需 sources.json | `vcsl-hand-drums/` |
| [FolkMusic](https://doi.org/10.5281/zenodo.8012071) | 璃月，琵琶、古筝与笛子分音，极高音另用 VPO 短笛 | 免费，CC BY 4.0 | 手动筛选、切片、单声道处理、调音及延音，需 origin.json | `liyue-takes/` |
| [Iowa 高音小提琴](https://theremin.music.uiowa.edu/MIS.html) | 璃月，ly2-harmonic 与高位泛音 | 免费，Iowa 校方使用条款 | 手动加工，需共用 origin.json | `liyue-takes/` |
| [Hypnotriod Dizi](https://freesound.org/people/Hypnotriod/packs/21613/) | 璃月，补充笛子高音，也提供独立 ly-dizi | 免费，CC0 1.0 | 手动，有损预听自然音与 origin.json | `liyue/dizi/` |
| [Pufermufin Guzheng](https://freesound.org/people/Pufermufin/sounds/396868/) | 旧 ly-guzheng，璃月当前主槽用 FolkMusic | 免费，CC0 1.0，据本地来源记录 | 手动，从公开预听截取并编制 origin.json | `liyue/guzheng/` |
| [xserra Pipa 1](https://freesound.org/people/xserra/sounds/162085/) | 旧 ly-pipa，另有 [Pipa 3](https://freesound.org/people/xserra/sounds/162087/) | 免费，CC BY 4.0，据本地来源记录 | 手动，从预听单声道切片、滤波、调音和淡化，需 origin.json | `liyue/pipa/` |
| [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) | 希望、璃月，底鼓、军鼓、边击、开闭踩镲 | 免费，CC0 1.0 | 手动筛选并分别准备 origin.json | `liyue/` |
| [VCSL shaker](https://github.com/sgossner/VCSL) | 希望、璃月、纳塔、衡山，沙锤 | 免费，CC0 1.0 | 手动筛选，需 origin.json | `liyue/shaker/` |
| [VCSL tom](https://github.com/sgossner/VCSL) | 希望、璃月、纳塔，嗵鼓 | 免费，CC0 1.0 | 手动筛选，需 origin.json | `liyue/tom/` |
| [VCSL gong](https://github.com/sgossner/VCSL) | 璃月，大锣 | 免费，CC0 1.0 | 手动筛选，需 origin.json | `liyue/gong/` |

FolkMusic 署名为 Zhen Li、Hao Zhou、Shusong Xing、Binhui Wang（2023），[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[组合音色](../engine/concert.py) 中的 VPO 定音鼓、钢片琴和 VSCO / VPO 分区小提琴可独立于民乐索引加载。旧版古筝的切片记录来自 [XSXB-Band-Samples](https://github.com/sparklecatta-lang/XSXB-Band-Samples)，与 FolkMusic 区分。各项 `origin.json`、`sources.json` 和 `mapping.json` 指本地映射，仓库没有提供这些第三方录音的整套加工结果。请勿用空清单冒充已安装。

## 空间、插件和构建依赖

下表覆盖本地发现的所有 VST3 模块。第三方 VST3 路径是 Nacre 扫描的根目录，保留厂商的子目录、x64 模块和配套资源。插件代码的许可不自动覆盖模型、预置与录音。

| 原始来源或项目入口 | 用途 | 许可与费用 | 获取方式 | 本地位置 |
| --- | --- | --- | --- | --- |
| [OpenAIR Jack Lyons](https://webfiles.york.ac.uk/OPENAIR/IRs/jack-lyons-concert-hall-university-york/Read%20Me.txt) | 轮舞，LP1、3、4 的 B-format，LP2 不参与当前混响 | 可免费下载，原始 Read Me 未列许可证，具体许可版本待核 | 脚本 F，约克大学原始文件 | `openair/` |
| [OpenAIR Spokane Woman’s Club](https://webfiles.york.ac.uk/OPENAIR/IRs/spokane-womans-club/Read%20Me.txt) | 枫丹，立体声 IR | 可免费下载，原始 Read Me 未列许可证，具体许可版本待核 | 脚本 F，约克大学原始文件 | `openair/` |
| [Nacre Live](../live/README.md) | 八首 v2 全部通道及五首旧包部分通道 | 本仓库提供源码，未见仓库级 LICENSE | 本地构建插件、库和清单 | `live/bin/` |
| [ArSonVerb](https://github.com/masarray/arsonverb/releases/tag/v1.0.1) | 宿主 Hall（希望、璃月、纳塔、须弥）与 Chamber（卡洛、衡山）的可选算法混响 | 免费，AGPL-3.0-only | 官网手动，Windows x64 VST3 | `plugins/` |
| [Dexed](https://github.com/asb2m10/dexed) | 宿主可选 FM 合成器，未见八首直接引用 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [Surge XT](https://github.com/surge-synthesizer/surge) | 可选合成器 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [Surge XT Effects](https://github.com/surge-synthesizer/surge) | 可选合成器效果器 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [DragonflyEarlyReflections](https://github.com/michaelwillis/dragonfly-reverb) | 可选早期反射 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [DragonflyHallReverb](https://github.com/michaelwillis/dragonfly-reverb) | 可选大厅混响 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [DragonflyPlateReverb](https://github.com/michaelwillis/dragonfly-reverb) | 可选板式混响 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [DragonflyRoomReverb](https://github.com/michaelwillis/dragonfly-reverb) | 可选房间混响 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [ValhallaSupermassive](https://valhalladsp.com/shop/reverb/valhalla-supermassive/) | 可选延迟与混响 | 免费，厂商闭源许可 | 官网手动，Windows x64 VST3 | `plugins/` |
| [NeuralAmpModeler](https://github.com/sdatkinson/NeuralAmpModelerPlugin) | 可选箱头、箱体模型播放器 | 免费，插件代码 MIT | 官网手动，Windows x64 VST3 | `plugins/` |
| [AIDA-X](https://github.com/AidaDSP/AIDA-X) | 可选吉他模型播放器 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [Proteus](https://github.com/GuitarML/Proteus) | 可选音箱与踏板模型播放器 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [BYOD](https://github.com/Chowdhury-DSP/BYOD) | 可选吉他失真与效果链 | 免费，GPLv3 | 官网手动，Windows x64 VST3 | `plugins/` |
| [ChowCentaur](https://github.com/jatinchowdhury18/KlonCentaur) | 可选过载单块 | 免费，项目代码 BSD-3-Clause | 官网手动，Windows x64 VST3 | `plugins/` |

[约克大学的项目说明](https://pure.york.ac.uk/portal/en/projects/virtual-acoustics-and-auralisation-database/)提及 Creative Commons，但没有逐份确认上述 IR 的版本及条件。Valhalla 官网可能限制自动访问，若遇 403 请从厂商主页手动查找 Supermassive。

[Steinberg VST3 接口头文件](https://github.com/steinbergmedia/vst3_pluginterfaces)供编译使用，当前上游为 MIT。按[构建说明](../live/README.md)指定 SDK，不放在采样库里。FL Studio 与换轨示例 Kontakt、Keyscape、Ample Guitar 由各厂商授权，仓库不提供安装介质。后面三个品牌只举例说明换音色，未在这些 FLP 中绑定。Nacre 的[房间算法](../engine/rooms.py)缺少 IR 时可合成空间，未安装 ArSonVerb 也会用预览混响。

## 其他本机素材与可替换音源

以下只确认出现在本地素材目录，未从公开作品取得逐轨使用证据。无需为打开 v2 工程安装。所有路径仍相对 `library/`。检查器用 `--all` 才列出这些文件。

| 原始来源或项目入口 | 用途 | 许可与费用 | 获取方式 | 本地位置 |
| --- | --- | --- | --- | --- |
| [DrumGizmo MuldjordKit](https://github.com/sfzinstruments/DrumGizmo.MuldjordKit) | DrumGizmo 鼓组的旧版 SFZ 移植 | 免费，CC BY 4.0 | 手动下载 | `sample_packs/DrumGizmo-MuldjordKit-SFZ/` |
| [Salamander Drumkit](https://github.com/endolith/Salamander-Drumkit) | Rytmenpinne 鼓组 | 免费，CC BY-SA 3.0 | 手动下载 | `sample_packs/Salamander-Drumkit-Full/` |
| [SamsSonor](https://github.com/sfzinstruments/SamsSonor) | Force 3001 鼓组 | 免费，CC BY-SA 4.0 | 手动下载 | `sample_packs/SamsSonor-Force3001-Drums/` |
| [Wilkinson Audio Naked Drums](https://github.com/sfzinstruments/WilkinsonAudio.NakedDrums) | 多话筒鼓组 | 免费，CC BY 4.0 | 手动下载 | `sample_packs/WilkinsonAudio-NakedDrums-SFZ/` |
| [Alesis SR-16 Drum Samples](https://github.com/avarasp/SR16-drum-samples-free-pack) | 鼓机单击 | 免费，分发仓库 MIT，硬件原波形权利另核 | 手动下载 | `sample_packs/Alesis-SR16-Drum-Pack/` |
| [Boochi44 Free Drum Samples](https://github.com/Boochi44/free-drum-samples) | 电子鼓单击 | 免费，CC0 1.0 | 手动下载 | `sample_packs/Boochi44-CC0-Drum-Samples/` |
| [Dirt-Samples](https://github.com/tidalcycles/Dirt-Samples) | 打击和单次音效 | 可下载，无统一授权证据，逐项核对 | 手动下载 | `sample_packs/Dirt-Samples-2000-OneShots/` |
| [Free Riser Producer Kit](https://github.com/GareBear99/Free-Riser-Producer-Kit) | 过渡音效 | 上游 GitHub 免费，README 允许制作使用，禁止独立重新打包原采样 | 手动下载 | `sample_packs/Free-Riser-Producer-Kit/` |
| [Sounds of KSHMR Vol. 2（候选）](https://splice.com/sounds/packs/dharma-studio/sounds-of-kshmr-vol-2/samples) | 仅见 KSHMR Orchestra Hit 02.wav，无法由文件名确定卷号、购买记录或曲目 | 商业付费，按 Splice 授权 | 自行核对订单。免费替代见下文 | `sample_packs/KSHMR-Orchestra/` |
| [Karoryfer Black and Green Guitars](https://github.com/sfzinstruments/karoryfer.black-and-green-guitars) | 电吉他 | 免费，CC0 1.0 | 手动下载 | `sample_packs/Karoryfer-BlackAndGreen-Guitars-SFZ/` |
| [Karoryfer Emilyguitar](https://github.com/sfzinstruments/karoryfer.emilyguitar) | 电吉他 | 免费，CC0 1.0 | 手动下载 | `sample_packs/Karoryfer-Emilyguitar-SFZ/` |
| [Karoryfer Growlybass](https://github.com/sfzinstruments/karoryfer.growlybass) | 贝斯 | 免费，CC0 1.0 | 手动下载 | `sample_packs/Karoryfer-Growlybass-SFZ/` |
| [Karoryfer Shinyguitar](https://github.com/sfzinstruments/karoryfer.shinyguitar) | 清音吉他 | 免费，CC0 1.0 | 手动下载 | `sample_packs/clean_guitar_v14/karoryfer_shinyguitar/` |
| [Witch’s Strat](https://github.com/NeoSoundFonts/witch-strat) | 电吉他 DI | 免费，CC0 1.0 | 手动下载 | `sample_packs/clean_guitar_v14/witch-strat/` |
| [Damien’s Funky Guitar](https://github.com/sfzinstruments/DamiensFunkyGuitar) | 吉他 SFZ 移植 | 可下载，随附 README 未明确采样许可 | 手动下载 | `sample_packs/clean_guitar_v14/DamiensFunkyGuitar/` |
| [Ovation Guitar](https://github.com/sfzinstruments/OvationGuitar) | 吉他 SFZ 移植 | 可下载，随附 README 未明确采样许可 | 手动下载 | `sample_packs/clean_guitar_v14/OvationGuitar/` |
| [Panflute](https://github.com/SamsterBirdies/panflute) | 竹排箫 | 免费，CC0 1.0 | 手动下载 | `sample_packs/breathy_flutes/panflute_samster/` |
| [VCSL 低音直笛](https://github.com/sgossner/VCSL) | 气鸣乐器 | 免费，CC0 1.0 | 手动下载 | `sample_packs/breathy_flutes/vcsl_bass_recorder/` |
| [VCSL 次中音直笛](https://github.com/sgossner/VCSL) | 气鸣乐器 | 免费，CC0 1.0 | 手动下载 | `sample_packs/breathy_flutes/vcsl_tenor_recorder/` |
| [VCSL 陶笛](https://github.com/sgossner/VCSL) | 气鸣乐器 | 免费，CC0 1.0 | 手动下载 | `sample_packs/breathy_flutes/vcsl_ocarina_typical/` |
| [GuitarML Proteus 音色包](https://guitarml.com/tonelibrary/tonelib-pro.html) | 吉他音箱或踏板模型 | 提供免费下载，模型逐项核对，勿套用插件许可 | 手动下载 | `sample_packs/GuitarML-Proteus-TonePacks/` |
| [GuitarML Proteus 单个模型](https://guitarml.com/tonelibrary/tonelib-pro.html) | 吉他音箱或踏板模型 | 提供免费下载，模型逐项核对，勿套用插件许可 | 手动下载 | `sample_packs/GuitarML-Proteus-Tones/` |
| [NAM 清音模型](https://www.neuralampmodeler.com/) | 文件名列 Phillipe P、Sascha S、Tim R，含 Bug333、VOX AC15、Dirty Shirley、Twin、5152、JCM2000 | 模型原始发布页与授权待核，链接仅为播放器官网 | 按模型名核对作者与许可 | `sample_packs/clean_guitar_v14/nam_clean_amps/` |
| [Proteus default IR](https://raw.githubusercontent.com/GuitarML/Proteus/main/resources/default_ir.wav) | 箱体响应 Proteus_default_ir.wav | 与上游默认 IR 字节相同，独立再分发授权待核 | 手动下载并按本行所示文件名保存 | `sample_packs/clean_guitar_v14/clean_cab_irs/` |

商业音效可尝试用 VPO 铜管与打击声部自行编写齐击，鼓组可换用 [Virtuosity Drums](https://github.com/sfzinstruments/virtuosity_drums) 或 [MuldjordKit](https://github.com/sfzinstruments/DrumGizmo.MuldjordKit)。这些都要重新配器和调参，无法保证与商业素材等效。模型、DI 和 IR 还需在自己的宿主中接好效果链。请勿把原始采样加入公共 ZIP。

## 可运行的素材工具

先按[安装说明](Setup.md)准备 Python 依赖。在仓库根目录按需单独执行，代号与表中对应。下载可能较大，受上游网址、TLS、版本和网络条件影响。没有对所有上游完成全量重新下载。请保留原始许可与索引，核对下载日志后重启宿主。

```powershell
# A   VPO，只选所需包，避免额外下载
python tools/get_orchestra.py vpo-waves vpo-standard
# B   Iowa 分音
python tools/get_iowa.py
# C   Iowa 音阶与本地切片
python tools/get_recitals.py violin viola cello doublebass Bbclarinet flute oboe bassoon Frenchhorn
python tools/cut_recitals.py violin viola cello doublebass Bbclarinet flute oboe bassoon Frenchhorn
# D   VCSL 选集
python tools/get_colors.py
# E   Salamander，使用 music/piano 暂存并注册到 library/salamander
python music/get_piano.py
# F   两处 OpenAIR 空间
python tools/get_halls.py
```

[工具代码](../tools/)中的下载器还列有 [Philharmonia](https://philharmonia.co.uk/resources/sound-samples/) 旧归档入口。未在这些工程或 Live 槽位中确认引用，脚本 A 不下载它。可选 MusicRNN 旋律生成模型放在 `library/improv/`，不参与现有作品的音色播放。
