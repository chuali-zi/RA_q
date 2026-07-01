# 安装 · shadow-volcengine-refs

**维护源（唯一真相）**：`<repo>/skills/shadow-volcengine-refs/`

修改 skill 只改此目录，再同步到各 Agent 的技能路径。

## Cursor（项目内，推荐）

已配置时路径为：

```
<repo>/.cursor/skills/shadow-volcengine-refs/
```

首次克隆仓库后，在项目根执行（Windows PowerShell）：

```powershell
New-Item -ItemType Directory -Force -Path .cursor\skills | Out-Null
cmd /c mklink /J .cursor\skills\shadow-volcengine-refs skills\shadow-volcengine-refs
```

macOS / Linux：

```bash
mkdir -p .cursor/skills
ln -sfn ../../skills/shadow-volcengine-refs .cursor/skills/shadow-volcengine-refs
```

验证：在 Cursor 中打开 shadow 项目，Agent 应能发现 `shadow-volcengine-refs` skill。

## Cursor（全局）

```powershell
cmd /c mklink /J %USERPROFILE%\.cursor\skills\shadow-volcengine-refs D:\working_projects\shadow\skills\shadow-volcengine-refs
```

（将右侧路径换成你本机 shadow 仓库绝对路径。）

## Codex

```powershell
New-Item -ItemType Directory -Force -Path $env:USERPROFILE\.codex\skills | Out-Null
cmd /c mklink /J %USERPROFILE%\.codex\skills\shadow-volcengine-refs D:\working_projects\shadow\skills\shadow-volcengine-refs
```

或在 Codex 项目配置中把 `skills/shadow-volcengine-refs` 加入 skills 搜索路径（视 Codex 版本而定）。

## Claude Code / Claude

```powershell
New-Item -ItemType Directory -Force -Path $env:USERPROFILE\.claude\skills | Out-Null
cmd /c mklink /J %USERPROFILE%\.claude\skills\shadow-volcengine-refs D:\working_projects\shadow\skills\shadow-volcengine-refs
```

## 同步检查清单

更新 skill 后：

- [ ] 编辑的是 `skills/shadow-volcengine-refs/` 而非仅 junction 目标
- [ ] junction 仍指向正确目录（`dir .cursor\skills`）
- [ ] 运行 `python skills/shadow-volcengine-refs/scripts/validate_refs.py`
- [ ] 若 CLI/目录约定变了，同步 `README.md` 与 `references/volcengine/README.md`

## 卸载

删除各处的 junction 目录即可，不会删除 `skills/shadow-volcengine-refs` 源文件。
