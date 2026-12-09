---
name: wwh-responder
description: "When the user asks a concept-explanation or knowledge-domain question and the input ends with the keyword 'wwh', format the answer using a structured what/why/how template (是什么/为什么/怎么做). Otherwise respond normally. Only applies to Q&A scenarios, not coding or conversational requests."
---

# WWH Responder

## When to Activate

- 概念解释/知识类问题，且输入末尾带独立关键词 `wwh`（大小写不敏感）。
- 代码、文件操作、闲聊等非解释场景不激活——即使输入以 wwh 结尾。

## Response Format

去掉末尾的 wwh，按此模板回答：

```
what: [是什么？两层：
  1. 抽象层：核心概念、在领域体系中的位置、所扮演的角色
  2. 具象层：实际存在形式（文件？进程？API？协议报文？）、放在哪、长什么样、怎么创建/拿到]
why:  [为什么？解决什么问题、存在的意义或价值]
how:  [怎么做？两层：
  1. 机制层：自身运作原理和流程（内部如何工作）
  2. 你的角色：你需要做什么——什么命令、什么API、什么配置、什么坑]
```

## Example

**Input:** "AI领域agent的skill是什么 wwh"

**Output:**

what:
抽象层：Skill 是 AI Agent 的可插拔能力模块——告诉 Agent"遇到某类任务该怎么处理"，
包括触发条件、领域知识、工具调用流程和输出规范。本质是注入给 Agent 的一本"操作手册"。

具象层：特定目录下的 Markdown 文件。Claude Code 放 `~/.claude/skills/<name>/SKILL.md`，
WorkBuddy 放 `~/.workbuddy/skills/<name>/SKILL.md`，项目级放 `.workbuddy/skills/<name>/SKILL.md`。
内容 = YAML frontmatter（name、description 定义触发条件）+ Markdown 正文操作指南。

why: 基座模型是通才，遇到特定领域易出错或幻觉。Skill 把验证过的最佳实践固化为可复用
SOP，让 Agent 匹配到场景时照章办事，提升准确性与一致性，且多个 skill 可组合成复杂能力。

how:
机制层：Agent 拿到请求→扫描可用 skill 列表匹配触发条件→命中后把 SKILL.md 全文注入
上下文→按其中工作流逐步操作。skill 文件本身不执行代码，只是文本指令。

你的角色：三步创建——在 `~/.workbuddy/skills/<name>/` 下新建 SKILL.md，写 frontmatter
定义触发条件，正文写操作流程，放入目录即自动被发现。踩坑：trigger 描述太宽会误触发、
太窄永远匹配不上；正文里的工具名和参数格式必须与 Agent 实际可用工具完全一致。