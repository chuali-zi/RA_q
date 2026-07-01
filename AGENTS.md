# Shadow — Agent 指引

配音对比测试仓库。处理火山 TTS、参考素材、**添加角色/新脚本**时，**先读 skill**：

**`skills/shadow-volcengine-refs/SKILL.md`** → 新建必看 **`scaffold.md`**

要点：

- 用户丢来的音频/图片/说明 + 声明 → Agent **自行维护** `references/volcengine/characters/<character_id>/`
- **添加角色 / 新脚本** → 必须用 `scaffold_character.py` / `scaffold_script.py`，禁止自由发挥目录结构
- 配音脚本在 `scripts/`；合成 CLI：`PYTHONPATH=src python -m shadow ...`
- 不要提交 `.env`；参考素材不要放进 `output/`

安装 skill 到 Cursor/Claude/Codex：`skills/shadow-volcengine-refs/INSTALL.md`
