# Shadow 火山参考 · 技术参考

## 官方文档

- [V3 HTTP Chunked](https://www.volcengine.com/docs/6561/1598757)
- [语音指令与标签](https://www.volcengine.com/docs/6561/1871062)
- [声音复刻 2.0 最佳实践](https://www.volcengine.com/docs/6561/2298705)
- [音色列表](https://www.volcengine.com/docs/6561/1257544)

## API 能力边界

| 素材 | 合成 API 直传 | Shadow 做法 |
|------|--------------|-------------|
| 文本指令 / 引用上文 | ✅ `additions.context_texts` | `text/*.txt` |
| 会话上下文 | ✅ `additions.section_id` | 同脚本自动 UUID |
| 语音标签 `[...]` | ✅ 文本前缀 + `use_tag_parser` | 脚本 manifest `voice_tag` |
| 图片 | ❌ | `image/*_desc.txt` → `context_texts` |
| 复刻训练音频 | ❌（训练接口另说） | `audio/clone_prompt.wav` 本地保管 |
| 情感 | ✅ `audio_params.emotion` | 代码支持，manifest 未规范 |

**注意**：`context_texts` 数组仅第一个元素生效；`src/shadow/references/volcengine_resolver.py` 会将多条参考合并为一条。

## 输出音频配置

文档里的 **`audio_config`**（格式、采样率、语速、音量、音调）在 Shadow 中通过 **`.env`** 配置，映射到 `req_params.audio_params` 与 `additions.post_process.pitch`。

完整对照表、取值范围、代码落点见 **[audio-config.md](audio-config.md)**。

当前默认（未改 `.env` 时）：`mp3` + `24000` Hz，语速/音量/音调均为 `0`（不调整）。

## character manifest 完整示例

```yaml
character_id: xiao_yan
display_name: 萧炎

volcengine:
  speaker: zh_male_shaonianzixin_uranus_bigtts
  clone:
    speaker_id: null
    prompt_audio: audio/clone_prompt.wav
    transcript_file: text/clone_transcript.txt
  refs:
    voice_instruction:
      type: text
      file: text/voice_instruction.txt
    prior_context:
      type: text
      file: text/prior_context.txt
    visual:
      type: image
      file: image/character.png
      description_file: image/character_desc.txt
```

## script manifest 台词级示例

```yaml
script_id: doupo-tuihun-001
volcengine:
  session:
    reuse_section_id: true
  scene:
    type: text
    file: text/scene_context.txt
  lines:
    L003:
      voice_tag: "[怒目圆睁，掷地有声]"
      refs:
        highlight:
          type: text
          inline: "用铮铮爆发、掷地有声的语气说"
```

## voices.yaml

```yaml
characters:
  xiao_yan: zh_male_shaonianzixin_uranus_bigtts
```

角色级 `manifest.yaml` 里的 `speaker` 可覆盖此表；两者冲突时以 manifest 为准（resolver 优先 `speaker_override`）。

## 代码入口

| 模块 | 路径 |
|------|------|
| 加载 manifest | `src/shadow/references/loader.py` |
| 解析为 API 参数 | `src/shadow/references/volcengine_resolver.py` |
| 合成管线 | `src/shadow/providers/volcengine/pipeline.py` |

## character_id 命名

- 与 `scripts/*.md` → Characters 表 `character_id` **完全一致**
- snake_case，英文标识；显示名放 `display_name`
- 新建 id 前 grep 仓库：`scripts/`、`references/`、`voices.yaml`

## 音频复刻素材规范（训练用）

来自官方最佳实践：

- 时长 14–30 秒，wav，单轨，低噪声，单人声
- 文件名默认 `audio/clone_prompt.wav`
- **必须**提供与音频一致的文本：`text/clone_transcript.txt`（或 manifest `clone.transcript`）
- 训练完成后 `clone.speaker_id: S_xxx`（可用 `shadow clone train <character_id>` 自动写回）

## 声音复刻 CLI

```powershell
python -m shadow clone list
python -m shadow clone train megumin
python -m shadow clone status megumin
python -m shadow run konosuba-megumin-intro --with-clone
```

训练 API：`POST /api/v1/mega_tts/audio/upload`；合成 `S_` 音色自动使用 `X-Api-Resource-Id: seed-icl-2.0`。
