---
description: "Improve a rough art or sound idea into 3 ready prompts; makes nothing until you pick one"
argument-hint: "<your idea>"
disable-model-invocation: true
---

Improve the user's prompt idea for the **ai-artist** skill.

`SKILL` is `${CLAUDE_PLUGIN_ROOT}/skills/ai-artist`. If that path is not filled in or does not exist, it is `~/.claude/skills/ai-artist`.

1. Read `SKILL/references/prompt-help.md` and the route table in `SKILL/SKILL.md`.
2. Treat relative paths in them as relative to `SKILL`.
3. Answer in the format of `prompt-help.md`. Create no asset until the user picks a prompt.

If the idea is empty, look at the current game and suggest five one-line ideas.

Idea: $ARGUMENTS
