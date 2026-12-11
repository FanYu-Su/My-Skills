# My Skills

| Skill | 用途 | 调用方式 |
| --- | --- | --- |
| [guided-code-edits](.agents/skills/guided-code-edits/SKILL.md) | 交付可打开的完整源码文件，并逐处讲解修改 | 手动调用 |
| [Code Simplify](.agents/skills/code-simplify/SKILL.md) | 先审查代码，再删去重复校验、无效异常处理和多余封装 | 手动调用 |

## 在 Codex 中使用

在本仓库打开 Codex，输入 `# My Skills

| Skill | 用途 | 调用方式 |
| --- | --- | --- |
| [guided-code-edits](.agents/skills/guided-code-edits/SKILL.md) | 交付可打开的完整源码文件，并逐处讲解修改 | 手动调用 |
| [Code Simplify](.agents/skills/code-simplify/SKILL.md) | 先审查代码，再删去重复校验、无效异常处理和多余封装 | 手动调用 |

## 在 Codex 中使用

 选择技能，再写本次任务。

要在其他项目使用，把对应的技能目录完整复制到目标项目的 `.agents/skills/`。其中的 `agents/openai.yaml` 关闭 Codex 的自动调用，保留显式调用。

## 在 ChatGPT 中使用

在支持自定义技能的界面安装后，输入 `@` 并选择该技能。技能正文要求当前请求显式引用。ChatGPT 的调用设置取决于具体界面，仓库中的开关用于 Codex。

参考 [OpenAI 的 Skill 文档](https://learn.chatgpt.com/docs/build-skills)。
