# Shadow

AI 配音对比测试工具。从 `scripts/` 读取 Markdown 脚本，通过可插拔的 **provider** 调用不同配音模型合成台词；多模态参考素材统一放在 `references/`。

当前已接入：

- **火山引擎 · 豆包语音合成**（`volcengine`）
- **Cartesia · Sonic 3.5**（`cartesia`，基础 TTS 壳子）

## 目录结构

```
shadow/
├── .env.example
├── config/providers/            # 模型配置（音色映射等）
│   ├── volcengine/voices.yaml
│   └── cartesia/voices.yaml
├── scripts/                     # 配音脚本（Markdown）
├── references/                  # 多模态参考素材（文本/音频/图片）
│   └── volcengine/
│       ├── characters/          # 角色级参考（跨脚本复用）
│       └── scripts/             # 脚本/台词级参考
├── output/volcengine/<script_slug>/  # 按脚本分子目录
│   ├── lines/                        # 分句 mp3
│   ├── <script_id>_full.mp3          # 完整拼接版
│   └── <script_id>_manifest.json
├── docs/research/               # 调研文档
├── skills/                      # Agent Skills（Cursor / Claude / Codex）
│   └── shadow-volcengine-refs/  # 火山参考维护 skill
├── AGENTS.md                    # Codex/Agent 入口指引
└── src/shadow/
    ├── cli/
    ├── core/                    # 脚本解析（provider 无关）
    ├── references/              # 参考素材加载与 API 映射
    └── providers/volcengine/
```

## 快速开始

```powershell
pip install -r requirements.txt
copy .env.example .env

$env:PYTHONPATH = "src"
python -m shadow auth
python -m shadow refs list
python -m shadow refs show doupo-tuihun
python -m shadow dry-run doupo-tuihun
python -m shadow synthesize doupo-tuihun

# Sonic 3.5 / Cartesia
python -m shadow auth --provider cartesia
python -m shadow dry-run doupo-tuihun --provider cartesia
python -m shadow synthesize doupo-tuihun --provider cartesia
```

## 命令

| 命令 | 说明 |
|------|------|
| `shadow auth` | 本地鉴权检查（不调 API） |
| `shadow refs list` | 列出 `references/` 下的 manifest |
| `shadow refs show <script>` | 预览各台词映射到火山 API 的参考参数 |
| `shadow list` | 列出配音脚本 |
| `shadow dry-run <script>` | 预览合成计划（含 refs） |
| `shadow synthesize <script>` | 实际合成 |
| `shadow clone list` | 列出账号下复刻音色位 `S_xxx` |
| `shadow clone train <character_id>` | 用 `references/` 参考音频 API 训练并写回 manifest |
| `shadow clone status <character_id>` | 查询角色已绑定 speaker 训练状态 |
| `shadow run <script> --with-clone` | 先训练脚本涉及角色的复刻音色，再合成 |

复刻全流程示例（megumin）：

```powershell
python -m shadow clone list
python -m shadow clone train megumin
python -m shadow synthesize konosuba-megumin-intro
# 或一条命令
python -m shadow run konosuba-megumin-intro --with-clone
```

`.env` 需同时配置合成 `VOLCENGINE_API_KEY` 与复刻 `VOLCENGINE_APP_ID` + `VOLCENGINE_ACCESS_TOKEN`（见 `.env.example`）。

Cartesia / Sonic 3.5 需配置 `CARTESIA_API_KEY`，并设置 `CARTESIA_DEFAULT_VOICE_ID`、`CARTESIA_DEFAULT_FEMALE_VOICE_ID` / `CARTESIA_DEFAULT_MALE_VOICE_ID`，或在 `config/providers/cartesia/voices.yaml` 中按角色填写 voice id。解析顺序是：角色专属映射 → 语言/性别默认 → env 男/女默认 → 全局默认。

## 火山多模态参考（重要）

豆包 TTS 2.0 **不支持**在合成请求中直传图片/音频文件。Shadow 的 `references/` 目录用于：

| 素材 | 目录 | 接入 API 的方式 |
|------|------|----------------|
| 语音指令 / 引用上文 | `text/*.txt` | → `additions.context_texts` |
| 场景/画面描述 | `image/*_desc.txt` | → 文本注入 `context_texts` |
| 语音标签 | manifest `voice_tag` | → 前缀写入 `text`，可选 `use_tag_parser` |
| 多轮语境 | 自动 | → `additions.section_id`（同脚本共用） |
| 音色复刻音频 | `audio/clone_prompt.wav` + `text/clone_transcript.txt` | `clone train` API 训练；合成用 `S_xxx` + `seed-icl-2.0` |

详见 [references/volcengine/README.md](references/volcengine/README.md)。

## Agent Skill（投料维护）

用户把参考素材丢给 Agent 时，Agent 应按 skill 自行维护 `references/volcengine/characters/`：

- Skill 源文件：`skills/shadow-volcengine-refs/SKILL.md`
- 输出音频 `.env` 说明：`skills/shadow-volcengine-refs/audio-config.md`
- 安装：`skills/shadow-volcengine-refs/INSTALL.md`
- 新增/脚手架规范：[scaffold.md](skills/shadow-volcengine-refs/scaffold.md)
- 校验：`python skills/shadow-volcengine-refs/scripts/validate_refs.py`

## 添加新 provider

1. `src/shadow/providers/<name>/` 实现 `TTSProvider`
2. `providers/registry.py` 注册
3. `config/providers/<name>/` + `references/<name>/` 添加配置
4. 输出写入 `output/<name>/`

## 官方文档

- [V3 HTTP Chunked](https://www.volcengine.com/docs/6561/1598757)
- [语音指令与标签](https://www.volcengine.com/docs/6561/1871062)
- [声音复刻 2.0 最佳实践](https://www.volcengine.com/docs/6561/2298705)
- [音色列表](https://www.volcengine.com/docs/6561/1257544)
- [Cartesia TTS Bytes API](https://docs.cartesia.ai/api-reference/tts/bytes)
