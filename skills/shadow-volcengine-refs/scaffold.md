# 新增角色 / 新脚本规范

Agent **禁止**凭空写 Markdown 或随意命名目录。必须走本页流程。

## 一、新增角色（character）

触发词：添加角色、新建角色、新人物、create character

### 强制顺序（不可跳步）

```
1. 确认 character_id（snake_case，全库唯一）
2. 运行 scaffold_character.py
3. 若角色会出现在某脚本 → 编辑 scripts/*.md 的 Characters 表（一行）
4. validate_refs.py
5. 汇报
```

### 命名规则

| 项 | 规则 | 反例 |
|----|------|------|
| `character_id` | `^[a-z][a-z0-9_]{1,48}$` | `萧炎`, `XiaoYan`, `char-1` |
| 目录名 | 与 `character_id` 完全相同 | `characters/萧炎/` |
| `display_name` | 中文/日文显示名，放 manifest | 不要当 id 用 |

### 必改文件清单

| 文件 | 动作 |
|------|------|
| `references/volcengine/characters/<id>/manifest.yaml` | scaffold 生成 |
| `references/volcengine/characters/<id>/text/voice_instruction.txt` | scaffold 生成 |
| `config/providers/volcengine/voices.yaml` | scaffold 写入 `characters.<id>` |
| `scripts/*.md` → Characters 表 | **手工**加一行（若脚本需要此角色） |

### 命令

```bash
python skills/shadow-volcengine-refs/scripts/scaffold_character.py \
  xiao_yan 萧炎 \
  --speaker zh_male_shaonianzixin_uranus_bigtts \
  --voice-instruction "少年音，前段压抑后段爆发"
```

`--dry-run` 仅预览。

### 禁止

- 只建 `characters/` 不改 `voices.yaml`
- 只在聊天里描述角色而不落盘
- 使用未在 Characters 表登记的 `character_id` 写 Dialogue

---

## 二、新脚本（script）

触发词：新脚本、添加剧本、新建脚本、create script

### 强制顺序

```
1. 定 slug（文件名）与 script_id（Meta 表，建议 slug-001）
2. 运行 scaffold_script.py
3. 编辑 scripts/<slug>.md：Meta / Characters / Dialogue / Stage Notes
4. 为每个 character_id 确认 references/.../characters/<id>/ 与 voices.yaml 存在
5. 编辑 references/volcengine/scripts/<script_id>/manifest.yaml（scene、lines）
6. shadow show <slug> && validate_refs.py
7. shadow refs show <slug>
```

### 命名规则

| 项 | 规则 | 示例 |
|----|------|------|
| 脚本文件 | `scripts/<slug>.md`，slug 用 kebab-case | `doupo-tuihun.md` |
| `script_id` | Meta 表，建议 `<slug-base>-001` | `doupo-tuihun-001` |
| 参考目录 | `references/volcengine/scripts/<script_id>/` | 与 Meta 一致 |
| `line_id` | `L001` 起递增三位 | `L001`, `L002` |

### 必改文件清单

| 文件 | 动作 |
|------|------|
| `scripts/<slug>.md` | scaffold 生成，须填表 |
| `references/volcengine/scripts/<script_id>/manifest.yaml` | scaffold 生成 |
| `references/volcengine/scripts/<script_id>/text/scene_context.txt` | scaffold 从 --scene 写入 |

### 命令

```bash
python skills/shadow-volcengine-refs/scripts/scaffold_script.py \
  my-scene my-scene-001 "我的场景标题" \
  --language zh-CN \
  --scene "场景一句话描述"
```

### Dialogue 表约束

- 每行必须有 `line_id`, `character_id`, `text`
- `character_id` 必须出现在**同文件** Characters 表
- `emotion` / `direction` 可写在表里；有 `references/` 时优先维护 manifest，避免重复

### 禁止

- 自创 Meta 字段名（只用规范表头）
- `script_id` 与参考目录名不一致
- 只有 `scripts/*.md` 没有 `references/volcengine/scripts/<script_id>/`

---

## 三、新增角色 + 新脚本（组合）

用户说「做一个新桥段，两个新角色」：

1. 每个角色先 `scaffold_character.py`
2. 再 `scaffold_script.py`
3. 在脚本 Characters / Dialogue 填入刚创建的 id
4. 全套校验

---

## 四、校验命令

```bash
python skills/shadow-volcengine-refs/scripts/validate_refs.py
PYTHONPATH=src python -m shadow show <slug>
PYTHONPATH=src python -m shadow refs show <slug>
```

`validate_refs.py` 不检查 scripts 表完整性；`shadow show` 会校验 `script_id` 与 Dialogue 非空。
