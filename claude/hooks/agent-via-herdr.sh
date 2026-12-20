#!/usr/bin/env bash
# Subagents run as full Claude sessions in herdr tabs, where they load CLAUDE.md and the user can watch them.
# web-fetch is exempt: it stands in for a missing WebFetch tool, it is not delegated work.
[[ ${HERDR_ENV:-} == 1 ]] || exit 0
[[ $(jq -r '.tool_input.subagent_type // ""') == web-fetch ]] && exit 0

jq -n '{hookSpecificOutput: {
  hookEventName: "PreToolUse",
  permissionDecision: "deny",
  permissionDecisionReason: "Subagents run in herdr, not the Agent tool. Follow the \"subagents\" section of ~/.claude/CLAUDE.md: write a self-contained task file, herdr tab create, herdr agent start --kind claude, herdr agent prompt."
}}'
