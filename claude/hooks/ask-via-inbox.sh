#!/usr/bin/env bash
# Questions for the user go to one inbox instead of sitting in whichever herdr tab asked them.
[[ ${HERDR_ENV:-} == 1 ]] && command -v inbox >/dev/null || exit 0
cat >/dev/null

jq -n '{hookSpecificOutput: {
  hookEventName: "PreToolUse",
  permissionDecision: "deny",
  permissionDecisionReason: "Ask the user through the inbox, not AskUserQuestion: run `inbox ask --title ... --body ... --option ... --option ... --recommend ...` (see `inbox ask --help`), then end your turn. The answer arrives as your next prompt."
}}'
