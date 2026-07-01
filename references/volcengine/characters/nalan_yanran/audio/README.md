# 声音复刻训练素材（可选）

火山声音复刻 2.0 要求：

- 时长 14–30 秒，wav 格式
- 低噪声、单人、单轨
- 训练完成后将 `speaker_id`（`S_xxx`）填入 `manifest.yaml` 的 `volcengine.clone.speaker_id`

合成 API **不会**随请求上传此文件；它仅作为本地素材管理。

将参考音频命名为 `clone_prompt.wav` 放在此目录即可。
