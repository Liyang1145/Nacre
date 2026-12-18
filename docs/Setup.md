# 运行与素材

## 启动与构建

Windows 64 位、Python 3.12 是本次的测试环境。用 [根目录说明](../README.md#本地运行) 安装依赖即可启动浏览器版。手动启动服务时可在根目录运行以下命令，然后访问本机地址。

```powershell
.\.venv\Scripts\python.exe -m uvicorn engine.api:app --host 127.0.0.1 --port 17843
```

本机桌面版另有 WebView2 壳。若需自行构建，请先阅读 [构建脚本](../tools/build.py) 中的 Windows 编译器、浏览器和 WebView2 SDK 要求，在项目根目录执行 `python -m tools.build`。预编译程序和运行库需要另行构建或安装。

## 声音从哪里来

请先查看[音色库与插件来源指南](Soundbanks-and-Plugins.md)。在根目录运行 `python -B tools/check_soundbanks.py` 可以离线查看缺项与获取地址。需要全插件 FLP 时按 [Nacre Live 说明](../live/README.md)准备本地插件和库，再打开 [v2 全插件包](../README.md#fl-studio-工程与-midi-下载)。工程 ZIP 不含插件和实录库。

- [预览引擎](../engine/preview.py) 按音色编号、音域和奏法合成波形。未安装对应采样时自动启用。录音库可提供更具体的分弓、发音与力度变化。
- [音源映射](../engine/bank.py) 与 [音色目录](../engine/preview.json) 一起决定可选声部。项目根目录下的 `library/` 用来放本机资源。安装自己的授权素材后重启。请留意每个库的目录、文件名和映射方式，随意拖入的 WAV 需作为音频素材使用。
- [音源工具](../tools/) 中的 get 系列用于准备特定素材。调用可能从上游下载大文件。请先检查来源、下载量、许可、目标目录和依赖。部分资源流程需要具有相应版本的上游索引。首次运行无需调用这些工具。
- 原制作环境用到的资源包括 [VSCO 2 CE](https://github.com/sgossner/VSCO-2-CE)、[VCSL](https://github.com/sgossner/VCSL)、[Virtual Playing Orchestra](https://virtualplaying.com/virtual-playing-orchestra/)、[Iowa MIS](https://theremin.music.uiowa.edu/MIS.html) 及其他本地音色。公开工程使用自制预听替代单独的原始录音文件。
- 缺少原空间响应时使用合成空间。MusicRNN 旋律生成和外部 VST3 各有额外依赖。仓库不提供模型权重、原厂安装介质或第三方插件二进制。

## 本地文件与排错

保存前备份自己的源工程。工程在 `projects/`，导出在 `exports/`，媒体在 `media/`，临时数据在 `_work/`。公开的八首听写与两份原创示例之外，本机工程和导出等默认不纳入版本管理。自建工程如果引用本地音频，换机时还需带上对应媒体和插件。

普通安装可运行 `python -m pytest -q` 核对公开版数据。完整制作环境的专项测试还会读取对应乐器、模型或本机插件。若找不到 FL 空白模板，请查 [FL Studio 交换](FL-Studio.md)。
