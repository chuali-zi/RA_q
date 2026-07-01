# 火山引擎 · 豆包 TTS 2.0 参考素材映射

官方文档：

- [V3 HTTP Chunked API](https://www.volcengine.com/docs/6561/1598757)
- [语音指令与标签](https://www.volcengine.com/docs/6561/1871062)
- [声音复刻 2.0 最佳实践](https://www.volcengine.com/docs/6561/2298705)

## 能力边界（重要）

| 本地素材类型 | API 是否直传 | Shadow 处理方式 |
|-------------|-------------|------------------|
| 文本指令 / 引用上文 | ✅ `additions.context_texts` | 直接映射 |
| 多轮语境 | ✅ `additions.section_id` | 同脚本自动共用 UUID |
| 语音标签 `[...]` | ✅ `use_tag_parser` + 文本前缀 | 台词级配置 |
| 图片参考 | ❌ 不支持上传 | 用 `description` / `description_file` 转为文本注入 `context_texts` |
| 音频音色参考（复刻） | ❌ 合成时不传音频 | `audio/clone_prompt.wav` + `text/clone_transcript.txt`；`shadow clone train` 后写 `speaker_id` |
| 情感枚举 | ✅ `audio_params.emotion` | 后续可扩展 |

> `context_texts` 数组**仅第一个元素生效**，Shadow 会把多条文本参考合并为一条再发送。

## manifest.yaml 结构

### 角色级 `characters/<character_id>/manifest.yaml`

```yaml
character_id: nalan_yanran
display_name: 纳兰嫣然
volcengine:
  speaker: zh_female_cancan_uranus_bigtts   # 可选，覆盖 config/providers/volcengine/voices.yaml
  clone:
    speaker_id: null                          # 训练后自动或手动填 S_xxx
    prompt_audio: audio/clone_prompt.wav      # 14–30s 单轨 wav，仅用于训练
    transcript_file: text/clone_transcript.txt  # 与音频一致的文本（训练必填）
  refs:
    voice_instruction:
      type: text
      file: text/voice_instruction.txt
    visual:
      type: image
      file: image/character.png
      description_file: image/character_desc.txt
```

### 脚本级 `scripts/<script_id>/manifest.yaml`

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

## CLI

```powershell
python -m shadow refs list
python -m shadow refs show doupo-tuihun
python -m shadow clone list
python -m shadow clone train megumin
python -m shadow run konosuba-megumin-intro --with-clone
python -m shadow dry-run doupo-tuihun   # 合成预览（含 refs）
```
