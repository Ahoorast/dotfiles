#!/usr/bin/env bash
# Subagent names carry their role so the Agents list can rank them (herdr-role.sh) and pickers can filter by it.
[[ ${HERDR_ENV:-} == 1 ]] || exit 0
read -ra words <<<"$(jq -r '.tool_input.command // ""')"

for i in "${!words[@]}"; do
  [[ ${words[i]} == herdr && ${words[i+1]} == agent && ${words[i+2]} == start ]] || continue
  name=${words[i+3]//[\"\']/}
  case "$name" in impl-*|review-*|e2e-*) exit 0 ;; esac
  jq -n --arg name "$name" '{hookSpecificOutput: {
    hookEventName: "PreToolUse",
    permissionDecision: "deny",
    permissionDecisionReason: "herdr agent name \"\($name)\" has no role prefix. Name subagents impl-<task>, review-<task> or e2e-<task>."
  }}'
  exit 0
done
