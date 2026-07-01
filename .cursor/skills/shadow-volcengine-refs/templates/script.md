# {{TITLE}}

> AI 配音对比测试脚本 · {{SUBTITLE}}

---

## Meta

| field | value |
|-------|-------|
| `script_id` | `{{SCRIPT_ID}}` |
| `title` | {{TITLE}} |
| `source` | {{SOURCE}} |
| `language` | `{{LANGUAGE}}` |
| `scene` | {{SCENE}} |
| `target_duration_sec` | `{{TARGET_DURATION_SEC}}` |
| `note` | {{NOTE}} |

---

## Characters

| character_id | name | gender | age_hint | voice_note |
|--------------|------|--------|----------|------------|
| `{{CHARACTER_ID}}` | {{CHARACTER_NAME}} | {{GENDER}} | {{AGE_HINT}} | {{VOICE_NOTE}} |

---

## Dialogue

| line_id | character_id | text | emotion | direction | est_sec |
|---------|--------------|------|---------|-----------|---------|
| `L001` | `{{CHARACTER_ID}}` | {{LINE_TEXT}} | {{EMOTION}} | {{DIRECTION}} | {{EST_SEC}} |

**预估总时长：约 {{TARGET_DURATION_SEC}} 秒**

---

## Stage Notes

- {{STAGE_NOTE_1}}

---

## JSON Mapping Hint

```text
script.meta          → Meta 表
script.characters[]  → Characters 表（character_id 为主键）
script.lines[]       → Dialogue 表（按 line_id 排序）
```
