---
name: shadow-volcengine-refs
description: >-
  Maintains Shadow project Volcengine TTS reference assets (references/volcengine/characters,
  scripts manifests, voices.yaml) and runs shadow CLI (auth, refs, dry-run, synthesize).
  Use when working in the shadow repo, when the user drops audio/image/text ref files for dubbing,
  declares character reference updates, asks to add a new character or new dubbing script,
  mentions 添加角色/新脚本/新建人物/scaffold, 多模态参考/context_texts/声音复刻, or maintain
  character refs for 火山/豆包 TTS. Agent MUST use scaffold scripts and templates—never improvise file layout.
---

# Shadow · 火山豆包 TTS 参考维护

本 skill 的**唯一维护源**在本目录：`skills/shadow-volcengine-refs/`。改 skill 只改这里，再按 [INSTALL.md](INSTALL.md) 同步到各 Agent。

## 禁止自由发挥（硬约束）

以下任务 **必须先读 [scaffold.md](scaffold.md)**，并用 `scripts/scaffold_*.py` 或 `templates/` 生成骨架，**禁止**手写随意目录结构：

| 用户意图 | 必须执行 |
|----------|----------|
| 添加/新建**角色** | `scaffold_character.py` → 更新 `voices.yaml` → 若需出镜则改 `scripts/*.md` Characters 表 |
| 新建**配音脚本** | `scaffold_script.py` → 编辑 `scripts/<slug>.md` 四张表 → `references/.../scripts/<script_id>/` |
| 角色 + 脚本一起建 | 先角色 scaffold，再脚本 scaffold，再填 Dialogue |

未走 scaffold 的产出视为**不合规**，须重做。

## Agent 核心职责（必读）

用户会把参考素材（音频、图片、文本说明）**直接丢给 Agent**，并附带简短声明。Agent **必须自行维护** `references/volcengine/characters/<character_id>/`，不要只描述做法而不落盘。

### 必须做的事

1. **解析用户声明**（见下方投料格式）
2. **写入正确路径**（`text/`、`audio/`、`image/`）
3. **更新 `manifest.yaml`**（新增或修改 `refs` / `clone` / `speaker`）
4. **图片必须补文本**：API 不支持直传图片 → 写 `image/*_desc.txt` 或 `description_file`
5. **音频复刻素材**：保存为 `audio/clone_prompt.wav`（或 manifest 指定路径），`purpose: voice_clone`；合成用 `speaker_id`，不在请求里传音频
6. **同步音色表**：新角色或改 speaker → 更新 `config/providers/volcengine/voices.yaml` 的 `characters`
7. **校验**：运行 `python skills/shadow-volcengine-refs/scripts/validate_refs.py` 与 `python -m shadow refs show <script>`
8. **合成并交付完整版**：`python -m shadow synthesize <script>` 后，确认 `output/<provider>/<script_slug>/` 下已有分句 `lines/` 与根目录的 `<script_id>_full.<format>` 完整拼接录音；向用户汇报时**必须附上完整版路径**
9. **汇报**：列出改动文件、映射到的 API 字段、未决项（如缺 `speaker_id`）

### 不要做的事

- 不要把参考素材散落在聊天目录或 `output/`；统一进 `references/`
- 不要假设火山 API 接受图片/音频直传
- 不要改 `.env` 里的密钥；不要提交 `.env`
- 用户未给 `character_id` 时，不要瞎建目录——从声明或 `scripts/*.md` 的 Characters 表推断，推断不了再问

## 用户投料声明格式

用户可能用自然语言或键值块。Agent 应提取：

| 字段 | 必填 | 说明 |
|------|------|------|
| `character_id` | 是* | snake_case，与 `scripts/*.md` 的 `character_id` 一致 |
| `ref_kind` | 是 | 见下表 |
| `scope` | 否 | `character`（默认）/ `script:<script_id>` / `line:<line_id>` |
| `note` | 建议 | 用户意图；用于写 `text/*.txt` 或 `image/*_desc.txt` |

\* 若声明的是整场景而非角色，用 `scope: script:<script_id>`，写入 `references/volcengine/scripts/<script_id>/`

### ref_kind 与落盘位置

| ref_kind | 目录 | manifest 键 | API 映射 |
|----------|------|-------------|----------|
| `voice_instruction` | `text/voice_instruction.txt` | `refs.voice_instruction` | `context_texts` |
| `prior_context` | `text/prior_context.txt` | `refs.prior_context` | `context_texts`（引用上文） |
| `visual` | `image/*` + `image/*_desc.txt` | `refs.visual` | 描述 → `context_texts` |
| `clone_audio` | `audio/clone_prompt.wav` | `clone.prompt_audio` | 仅训练；合成用 `clone.speaker_id` |
| `style_note` | `text/style_note.txt` | `refs.style_note` | `context_texts` |
| `scene` | `scripts/.../text/scene_context.txt` | `scene` | `context_texts` |
| `line_delivery` | 脚本 manifest `lines.<id>.refs` | `inline` 或 `file` | `context_texts` |
| `voice_tag` | 脚本 manifest `lines.<id>.voice_tag` | 前缀写入合成 `text` | 可选 `use_tag_parser` |

## 维护工作流

### A. 用户丢来新角色参考包

```
进度:
- [ ] 1. 确认 character_id（对照 scripts/*.md Characters 表）
- [ ] 2. 创建 references/volcengine/characters/<id>/ 骨架
- [ ] 3. 保存用户文件到 text|audio|image/
- [ ] 4. 编写/更新 manifest.yaml
- [ ] 5. 更新 config/providers/volcengine/voices.yaml
- [ ] 6. validate_refs.py + shadow refs show
- [ ] 7. 向用户汇报
```

骨架：

```
references/volcengine/characters/<character_id>/
├── manifest.yaml
├── text/
├── audio/
└── image/
```

`manifest.yaml` 最小模板：

```yaml
character_id: <character_id>
display_name: <中文名>
volcengine:
  speaker: <volcengine_speaker_id>   # 可选，见 voices.yaml
  clone:
    speaker_id: null
    prompt_audio: audio/clone_prompt.wav
  refs:
    voice_instruction:
      type: text
      file: text/voice_instruction.txt
```

### B. 用户丢来单文件更新（最常见）

1. 根据 `ref_kind` 覆盖或新增对应文件
2. 若 `note` 与现有 `text` 冲突，**合并为更短的一条指令**（`context_texts` 仅首元素生效，Shadow 会合并多条为一句）
3. 更新 manifest 中对应 `refs` 条目
4. 跑校验

### C. 声音复刻（CLI 自动化）

```powershell
python -m shadow clone list
python -m shadow clone train <character_id>
python -m shadow run <script> --with-clone
```

训练前 manifest 需配置 `clone.prompt_audio` 与 `clone.transcript_file`（音频对应文本，避免 WER 失败）。成功后自动写回 `clone.speaker_id` 与 `voices.yaml`。

用户手动给出 `S_xxx` 时仍可写入 manifest：

```yaml
volcengine:
  clone:
    speaker_id: S_xxxxxxxx
```

并视情况把 `voices.yaml` 中该角色指向此 id。

### D. 新增角色 → 见 [scaffold.md §一](scaffold.md#一新增角色character)

### E. 新脚本 → 见 [scaffold.md §二](scaffold.md#二新脚本script)

## Shadow CLI（项目根执行）

```powershell
pip install -r requirements.txt
$env:PYTHONPATH = "src"

python -m shadow auth
python -m shadow refs list
python -m shadow refs show doupo-tuihun
python -m shadow clone list
python -m shadow clone train megumin
python -m shadow dry-run doupo-tuihun
python -m shadow synthesize doupo-tuihun
python -m shadow run konosuba-megumin-intro --with-clone
```

跨平台：

```bash
PYTHONPATH=src python -m shadow refs show doupo-tuihun
```

## 目录一览（不要搞混）

| 路径 | 用途 |
|------|------|
| `scripts/` | 配音脚本 Markdown（台词源） |
| `references/volcengine/characters/` | **角色多模态参考（Agent 主维护区）** |
| `references/volcengine/scripts/` | 脚本/台词级参考 |
| `config/providers/volcengine/voices.yaml` | character_id → speaker 默认映射 |
| `output/<provider>/<script_slug>/` | 某脚本的合成产物根目录（勿放参考素材） |
| `output/.../<script_slug>/lines/` | 分句音频（按 line_id 一条一个文件） |
| `output/.../<script_slug>/<script_id>_full.*` | **完整拼接版**（CLI 合成后自动生成，交付时优先给用户这个） |
| `output/.../<script_slug>/<script_id>_manifest.json` | 本次合成的元数据（含分句路径与 full 路径） |

`script_slug` 与 `scripts/<slug>.md` 文件名一致，例如 `konosuba-megumin-intro`。

### 合成产出检查（Agent 必做）

跑完 `shadow synthesize` 或 `shadow run` 后：

```
进度:
- [ ] 1. 分句文件在 output/<provider>/<script_slug>/lines/
- [ ] 2. 根目录存在 <script_id>_full.<format>（整段台词顺序拼接）
- [ ] 3. 向用户汇报：完整版路径 + 分句目录；缺 full 文件则检查合成是否报错
```

## 输出音频配置（audio_config）

全局输出参数在 **`.env`**，不要写进 `references/`：

| `.env` | 含义 |
|--------|------|
| `VOLCENGINE_AUDIO_FORMAT` | `mp3` / `wav` / `pcm` / `ogg_opus` |
| `VOLCENGINE_SAMPLE_RATE` | 采样率，默认 `24000` |
| `VOLCENGINE_SPEECH_RATE` | 语速 `[-50, 100]`，默认 `0` |
| `VOLCENGINE_LOUDNESS_RATE` | 音量 `[-50, 100]`，默认 `0` |
| `VOLCENGINE_PITCH_RATE` | 音调 `[-12, 12]`，默认 `0` |

详情见 [audio-config.md](audio-config.md)。用 `python -m shadow auth` 可预览当前值。

## 持续维护本 Skill

当项目出现以下变化时，**同步更新本目录** `SKILL.md` / `reference.md` / `examples.md` / `audio-config.md`：

- 新增 provider 或 `references/<provider>/` 布局变化
- CLI 子命令变更
- 火山 API 字段或能力边界变化
- 新增 ref_kind 或 manifest 约定

更新后执行 [INSTALL.md](INSTALL.md) 中的安装/sync 步骤，并在 PR 说明里写 `skill: shadow-volcengine-refs updated`。

## 延伸阅读

- **新增角色/脚本（必读）**：[scaffold.md](scaffold.md)
- **输出音频配置**：[audio-config.md](audio-config.md)
- API 与能力边界：[reference.md](reference.md)
- 投料与维护示例：[examples.md](examples.md)
- 各 Agent 安装：[INSTALL.md](INSTALL.md)
- 仓库内文档：`references/volcengine/README.md`、`README.md`
