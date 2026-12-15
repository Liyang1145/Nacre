# Nacre Live

Nacre Live 是 Windows x64 的 VST3 乐器。它读取 Nacre 工程使用的音色槽位，接收 FL Studio 钢琴卷帘直接发出的 MIDI。只想打开工程、看谱或改音符时，先用 [标准整包](../README.md#作品工程)，可以跳过以下构建步骤。

## 生成本机音色库

在项目根目录安装宿主 Python 依赖后运行以下命令。

```powershell
.\.venv\Scripts\python.exe -B live\bank.py
```

生成器按 [57 个固定槽位](slots.json) 写入 `live/bin/NacreLive.ncb` 和 `live/bin/bank.json`。若本机没有外部录音素材，生成的是约 306 MiB 的合成预听库。已有对应录音会优先使用。请保留已有音色库的备份，新建时程序会拒绝覆盖。改变槽位顺序会影响旧工程的音色。

## 构建乐器

需要 Windows x64、MinGW-w64 x64 的 g++，以及自备的 Steinberg VST3 SDK 接口头文件。SDK 根目录下应能找到 `pluginterfaces/base/funknown.h`。

```powershell
.\live\build.ps1 -SdkRoot 'E:\SDK\VST3'
```

输出 `live/bin/Nacre Live.candidate.vst3`。确认后另存为同一目录的 `Nacre Live.vst3`，保留相邻的 `NacreLive.ncb`。在 FL Studio 中将该本机路径加入扫描并确认插件能加载，再打开 Live 版 ZIP。宿主导出还会读取 `bank.json`。

## 兼容范围

《花与剑的轮舞》有 54 个插件通道，《枫丹》有 32 个，《须弥》有 58 个。其余通道使用包内 WAV。多个通道可以共享同一个音色槽位。源码编译、音色库生成、文件读取和 FL 内实际加载分别需要验证。插件与第三方 SDK、原录音库均由使用者自行配置。
