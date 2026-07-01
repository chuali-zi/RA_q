# 投料与维护示例

## 示例 1：用户丢音频 + 声明（Agent 自行维护 character）

**用户消息：**

```
character: xiao_yan
ref: clone_audio
备注：斗破动画萧炎少年音，给声音复刻用
[附件: xiao_yan_ref.wav]
```

**Agent 应执行：**

1. 若不存在则创建 `references/volcengine/characters/xiao_yan/`
2. 转换/保存为 `audio/clone_prompt.wav`（若非 wav 用 ffmpeg 转码并告知用户）
3. 更新 `manifest.yaml`：

```yaml
volcengine:
  clone:
    speaker_id: null
    prompt_audio: audio/clone_prompt.wav
```

4. 在 `text/voice_instruction.txt` 追加或更新用户备注要点（若与现有冲突，合并为一句）
5. 运行 `validate_refs.py` 与 `shadow refs show doupo-tuihun`

**回复用户模板：**

```
已维护 xiao_yan：
- 写入 references/volcengine/characters/xiao_yan/audio/clone_prompt.wav
- 更新 manifest.yaml clone.prompt_audio
说明：该文件用于声音复刻训练，合成 API 不会上传；训练完成后请提供 S_xxx 填入 clone.speaker_id
```

---

## 示例 2：用户丢角色立绘

**用户消息：**

```
角色 nalan_yanran，这是设定图，清冷大小姐
[附件: nalan.png]
```

**Agent 应执行：**

1. 保存 `image/character.png`（或用户文件名，同步改 manifest）
2. 写 `image/character_desc.txt`：

```
白衣少女，云岚宗少宗主气质，神情冷淡，站姿挺拔，萧家大厅场景
```

3. 更新 manifest `refs.visual`

---

## 示例 3：只改语音指令文本

**用户消息：**

```
megumin 再中二一点，像动画第一季自我介绍
```

**Agent 应执行：**

1. 编辑 `references/volcengine/characters/megumin/text/voice_instruction.txt`
2. 不改动音频/图片除非用户新附件
3. `shadow refs show konosuba-megumin-intro`

---

## 示例 4：台词级高光

**用户消息：**

```
doupo-tuihun L003 再爆一点，加语音标签
```

**Agent 应执行：**

1. 编辑 `references/volcengine/scripts/doupo-tuihun-001/manifest.yaml` 的 `lines.L003`
2. 调整 `voice_tag` 与 `refs.highlight.inline`
3. `shadow refs show doupo-tuihun`

---

## 示例 5：训练完成回填 speaker

**用户消息：**

```
xiao_yan 复刻好了，speaker_id S_abc123
```

**Agent 应执行：**

1. `manifest.yaml` → `clone.speaker_id: S_abc123`
2. `voices.yaml` → `xiao_yan: S_abc123`（或保留预设音色并注释说明）
3. `dry-run` 确认 speaker 列显示 `S_abc123`

---

## 示例 6：声明不全

**用户消息：**

```
[附件: ref.mp3]
```

**Agent 应：** 列出 `scripts/` 里已有角色请用户选 `character_id` 与 `ref_kind`；**不要**随便放进 `characters/unknown/`。

---

## 示例 7：用户要添加新角色

**用户消息：**

```
帮我加一个角色，云韵，女声清冷御姐，后面会用在斗破脚本里
```

**Agent 应执行（禁止手写目录）：**

```bash
python skills/shadow-volcengine-refs/scripts/scaffold_character.py \
  yun_yun 云韵 \
  --speaker zh_female_cancan_uranus_bigtts \
  --voice-instruction "清冷御姐，语速平稳，带宗门长老威严感"
```

然后在目标 `scripts/*.md` 的 Characters 表加一行 `yun_yun`（若用户已指定脚本则直接改，否则告知出镜时再补）。

---

## 示例 8：用户要新脚本

**用户消息：**

```
新建一个配音测试脚本，乌坦城比武，萧炎对加列奥
```

**Agent 应执行：**

1. 与用户确认 `slug`（如 `wutan-biwu`）和 `script_id`（`wutan-biwu-001`）
2. 确认角色是否已存在；不存在则先对各角色 `scaffold_character.py`
3. `scaffold_script.py wutan-biwu wutan-biwu-001 "乌坦城比武" --scene "..."`
4. 编辑 `scripts/wutan-biwu.md` 填满 Characters / Dialogue
5. `shadow show wutan-biwu` + `validate_refs.py`

**禁止：** 自己发明 Markdown 结构或把脚本放在 `test/`、`refs/` 等错误路径。
