# 纳塔 Natlan · v3

苑迪萌 / HOYO-MiX《纳塔 Natlan》非官方管弦、民族吹拨、部落打击与合唱声部独立听写重演。**76 条演奏轨**，**7,568 个起音**，284.77 秒（112 → 120 → 114 BPM）。

[可编辑 FLP 卷帘整包（76 个预听 WAV）](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_MIDI.zip) · [Nacre Live 插件版（31 轨插件 + 45 WAV）](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/FL-Studio/Nacre_Live.zip) · [Nacre 源工程](../../projects/纳塔%20Natlan%20·%20v3.nacre) · [完整 MIDI](Natlan.mid)

## A3 五线谱总谱与演奏谱包（55 声部 / 56 行谱表）

- **全编总谱（24 页 A3，含弯音附表）**：[PDF](Score/Natlan_Full_Score.pdf) · [MusicXML 4.0](Score/Natlan_Full_Score.musicxml) · [MuseScore 4](Score/Natlan_Full_Score.mscz)
- **演奏版总谱（34 页 A3，隐藏空行 + A–R 排练与弯音双向跳转）**：[PDF](Score/Natlan_Performance_Score.pdf) · [MusicXML 4.0](Score/Natlan_Performance_Score.musicxml) · [MuseScore 4](Score/Natlan_Performance_Score.mscz)
- **合排速查与便携谱包**：[合排速查 2 页 PDF](Score/Natlan_Rehearsal_Guide.pdf) · [演奏谱包 ZIP](https://raw.githubusercontent.com/Liyang1145/Nacre/main/examples/Natlan/Score/Natlan_Performance_Pack.zip)

## v2 → v3 不和谐音清剿与音准重校要点

- **根治短弓采样整体偏高约半音的问题**：二提琴与低音提琴短弓切换至校准过的第一组录音，336 次触发的音高绝对偏差中位数由 **103.04 音分降至 6.62 音分**；全曲 5,302 个可测音符的第 95 百分位偏差由 **99.88 音分降至 13.29 音分**；合唱采样中位数偏差 **7.95 → 5.27 音分**；定音鼓 **21.02 → 7.11 音分**。
- **全曲 26 条轨道 133 处和声撞音清理**：谱面相邻半音持续 ≥150 ms 由 **132 对降至 17 对**，计入采样中心与弯音后的实际相邻半音撞击由 **249 对降至 17 对**（重点清理 `0:28–0:54` 提琴/女高叠音、`1:56.4` 二提琴 C4/D♭4 同持、`2:36.39` 转 C♯ 和声时的中提琴 A 与二提琴 D 残留、`3:03–3:36` 竖琴/科拉琴/短弓声部撞击、`4:09.5` B♭4→B4 与 `4:25–4:34` 尾段半音冲突）。
- **纯净独立校验**：全曲零削波、零同键重叠，双 FLP（76 轨 7,568 音）与 960 PPQ MIDI 全部回读验证通过。

仓库仅包含纯独立器乐与合成合唱引导工程，不含原曲录音、分离人声干声或第三方改编谱。
