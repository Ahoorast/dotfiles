#!/usr/bin/env python3
"""A turn that ends with an ASK in chat but no `inbox ask` leaves the question where the user won't see it."""
import json
import os
import re
import shutil
import sys

ASK_LINE = re.compile(r"^[\s#>*-]*ASK\b", re.M)
QUEUE_COMMAND = re.compile(r"\binbox ask\s+(?!--help|-h\b)")


def is_prompt(entry):
    if entry.get("type") != "user" or entry.get("isMeta"):
        return False
    content = entry["message"]["content"]
    return isinstance(content, str) or any(part.get("type") == "text" for part in content)


def queues_question(entry):
    return entry.get("type") == "assistant" and any(
        part.get("type") == "tool_use" and QUEUE_COMMAND.search(part["input"].get("command", ""))
        for part in entry["message"]["content"])


def queued_this_turn(transcript_path):
    queued = False
    with open(transcript_path) as lines:
        for entry in map(json.loads, lines):
            queued = not is_prompt(entry) and (queued or queues_question(entry))
    return queued


if os.environ.get("HERDR_ENV") != "1" or not shutil.which("inbox"):
    sys.exit(0)
hook = json.load(sys.stdin)
# Blocking a second time could loop forever on a question that is already queued.
if hook.get("stop_hook_active"):
    sys.exit(0)
if ASK_LINE.search(hook.get("last_assistant_message") or "") and not queued_this_turn(hook["transcript_path"]):
    print(json.dumps({"decision": "block", "reason":
        "Your reply has an ASK that was not queued this turn. Run `inbox ask` for each open question "
        "(see `inbox ask --help`), then end your turn. If it is already open in the inbox (`inbox list`), just end your turn."}))
