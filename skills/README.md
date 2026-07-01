# Skills

本仓库可复用的 Agent Skills，供 **Cursor / Claude / Codex** 使用。

| Skill | 说明 |
|-------|------|
| [shadow-volcengine-refs](shadow-volcengine-refs/) | 维护火山豆包 TTS 多模态参考、`characters` 投料、Shadow CLI |

安装与同步见各 skill 目录下的 `INSTALL.md`。

**维护约定**：只编辑 `skills/<name>/` 源文件；通过 junction 同步到 `.cursor/skills/` 或用户全局 skills 目录。
