# References · 多模态参考素材

本目录存放配音对比测试的**参考素材**（文本指令、场景描述、音色训练音频、角色/场景图片等），与可执行脚本 `scripts/` 分离。

```
references/
└── volcengine/                 # 火山引擎豆包 TTS 专用
    ├── README.md               # API 字段映射说明
    ├── characters/             # 跨脚本共享的角色参考
    │   └── <character_id>/
    │       ├── manifest.yaml
    │       ├── text/
    │       ├── audio/
    │       └── image/
    └── scripts/                # 按 script_id 组织的场景/台词参考
        └── <script_id>/
            ├── manifest.yaml
            ├── text/
            ├── audio/
            └── image/
```

详细说明见 [volcengine/README.md](volcengine/README.md)。

**Agent 投料维护**：用户把音频/图片等参考丢给 Agent 时，由 Agent 按 skill 维护 `characters/` → 见 [skills/shadow-volcengine-refs/SKILL.md](../skills/shadow-volcengine-refs/SKILL.md)。
