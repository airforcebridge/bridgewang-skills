# bridgewang-skills

一个集中的 Agent Skill 仓库，方便分享与统一维护。每个子目录是一个独立技能，目录内含 `SKILL.md` 即为标准 Skill 结构。

## 技能列表

| 技能 | 目录 | 说明 |
|---|---|---|
| DCMM 2025 版 · 模型解释 | [`dcmm-2025-skill/`](./dcmm-2025-skill/) | 基于 GB/T 36073—2025《数据管理能力成熟度评估模型》，用于理解模型、查条款术语、做现状评估与差距分析 |

## 快速安装

用仓库自带的安装脚本，把某个技能装到本地 WorkBuddy 技能目录：

```bash
# 安装单个技能（推荐）
curl -fsSL https://raw.githubusercontent.com/airforcebridge/bridgewang-skills/main/install.sh | bash -s -- dcmm-2025-skill
```

脚本会把 `dcmm-2025-skill/` 复制到 `~/.workbuddy/skills/<目录名>/`。重开一个会话即可刷新技能列表。

### 手动安装

```bash
git clone https://github.com/airforcebridge/bridgewang-skills.git
cp -r bridgewang-skills/dcmm-2025-skill ~/.workbuddy/skills/
```

装完后在对话里说：「用 DCMM2025版-模型解释 讲讲数据资产域」。

## 添加新技能

1. 在根目录新建一个子目录，例如 `my-new-skill/`
2. 目录里放 `SKILL.md`（含 frontmatter：`name`、`description`），以及需要的 `references/`、`scripts/` 等
3. 在本 README 的技能列表里加一行
4. 提交推送即可

Skill 编写规范可参考 [Agent Skills 官方文档](https://agentskills.io/specification)。

## 说明

- 标准类技能只包含对原文的解读与结构化提炼，不含原文 PDF，版权归原发布方所有。
- 本仓库内容可自由用于学习、内部分享与二次加工，引用时请注明依据标准。
