# 输出音频配置（audio_config / audio_params）

官方控制台/部分文档称 **`audio_config`**；Shadow 使用的 V3 HTTP Chunked 接口请求体为 **`req_params.audio_params`**（音调另见 `additions.post_process.pitch`）。语义一致，字段名略有差异。

文档：[V3 HTTP Chunked](https://www.volcengine.com/docs/6561/1598757)

## 字段对照

| 文档 `audio_config` | Shadow `.env` | API 请求路径 | 取值 / 默认 | Shadow 状态 |
|---------------------|---------------|--------------|-------------|-------------|
| `format` | `VOLCENGINE_AUDIO_FORMAT` | `req_params.audio_params.format` | `wav` `mp3` `pcm` `ogg_opus`；默认 `mp3` | ✅ 已接入 |
| `sample_rate` | `VOLCENGINE_SAMPLE_RATE` | `req_params.audio_params.sample_rate` | `8000`–`48000`；默认 `24000` | ✅ 已接入 |
| `speech_rate` | `VOLCENGINE_SPEECH_RATE` | `req_params.audio_params.speech_rate` | `[-50, 100]`，`100`=2 倍速，`-50`=0.5 倍；默认 `0` | ✅ 已接入（`0` 时不发送） |
| `loudness_rate` | `VOLCENGINE_LOUDNESS_RATE` | `req_params.audio_params.loudness_rate` | `[-50, 100]`；默认 `0` | ✅ 已接入（`0` 时不发送） |
| `pitch_rate` | `VOLCENGINE_PITCH_RATE` | `additions.post_process.pitch` | `[-12, 12]`；默认 `0` | ✅ 已接入（`0` 时不发送） |
| `emotion` | — | `req_params.audio_params.emotion` | 部分音色支持 | ⚠️ 代码支持，manifest 未规范 |

**说明**：`0` 表示「不调整」，Shadow 为减小 payload **省略**该字段，由火山服务端按默认值处理。

## `.env` 示例

```env
VOLCENGINE_AUDIO_FORMAT=mp3
VOLCENGINE_SAMPLE_RATE=24000
VOLCENGINE_SPEECH_RATE=0
VOLCENGINE_LOUDNESS_RATE=0
VOLCENGINE_PITCH_RATE=0
```

## 代码落点

| 环节 | 文件 |
|------|------|
| 读取环境变量 | `src/shadow/providers/volcengine/settings.py` |
| 组装请求体 | `src/shadow/providers/volcengine/client.py` → `_build_payload()` |
| 本地预览配置 | `python -m shadow auth`（config 段含上述字段） |

## 实际发出的 JSON 片段（示例）

```json
{
  "req_params": {
    "text": "……",
    "speaker": "zh_female_xiaohe_uranus_bigtts",
    "audio_params": {
      "format": "mp3",
      "sample_rate": 24000,
      "speech_rate": 10,
      "loudness_rate": -5
    },
    "additions": {
      "context_texts": ["……"],
      "post_process": { "pitch": 2 }
    }
  }
}
```

## Agent 维护须知

- **全局音频参数**只改 `.env`（或 `.env.example` 注释），不要写进 `references/` manifest。
- **不要**把 `references/.../audio/clone_prompt.wav`（复刻训练素材）与输出 `format/sample_rate` 混淆。
- 用户问「语速/音量/音调怎么调」→ 改对应 `VOLCENGINE_*` 环境变量，并建议 `shadow auth` 确认。
- 台词级 `emotion` 若未来进 manifest，在 `reference.md` 能力表更新后再用。

## 与角色参考目录 `audio/` 的区别

| 路径 | 用途 |
|------|------|
| `references/.../characters/<id>/audio/` | 声音复刻**训练**参考，合成 API **不上传** |
| `.env` 中 `VOLCENGINE_AUDIO_*` | 合成**输出**音频编码与韵律参数 |
