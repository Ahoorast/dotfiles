#!/usr/bin/env python3
"""Before `herdr agent prompt`, every quote under "## The user's words" in a referenced brief must be the user's own words.

Claude's chat proposals leaked into briefs labelled as the user's requirements, and implementers built on them.
A brief ("Read and execute <file>") must carry that section; each `> ` line in it must appear in a user message of
this session's transcript. A quote may skip text with "..." or "…"; each piece must then appear.
"""
import json
import os
import re
import sys

HEADING = "## The user's words"
# A brief holds the user's words, measured facts and boundaries; any other section is where the orchestrator's
# reading of "what the user meant" slipped past the quote check.
SECTIONS = ("the user's words", "measured", "facts measured", "boundaries", "what done means")


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))
    sys.exit(0)


def norm(text):
    return re.sub(r"\s+", " ", text.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')).strip().lower()


def user_text(transcript_path):
    said = []
    with open(transcript_path) as lines:
        for line in lines:
            entry = json.loads(line)
            if entry.get("type") != "user" or entry.get("isMeta"):
                continue
            content = entry.get("message", {}).get("content")
            if isinstance(content, str):
                said.append(content)
            elif isinstance(content, list):
                said += [part.get("text", "") for part in content if part.get("type") == "text"]
    return norm("\n".join(said))


def quotes(brief):
    section = brief.split(HEADING, 1)[1]
    section = re.split(r"^## ", section, maxsplit=1, flags=re.M)[0]
    return [line[1:].strip().strip('"') for line in section.splitlines() if line.startswith(">") and line[1:].strip()]


if os.environ.get("HERDR_ENV") != "1":
    sys.exit(0)
hook = json.load(sys.stdin)
command = hook.get("tool_input", {}).get("command", "")
if "herdr agent prompt" not in command:
    sys.exit(0)

said = None
briefing = "read and execute" in command.lower()
paths = [p for p in re.findall(r"(/[^\s\"']+\.md)", command) if os.path.isfile(p)]
if briefing and not paths:
    deny("Name each brief by its literal absolute path, not a shell variable, so this hook can check it.")
for path in paths:
    brief = open(path).read()
    if HEADING not in brief:
        if briefing:
            deny(f"{path} is a brief without a \"{HEADING}\" section. A brief carries the user's words verbatim "
                 "(one `> ` line per quote), facts you measured, and boundaries. No design of your own.")
        continue
    for heading in re.findall(r"^## (.+)$", brief, flags=re.M):
        if not heading.strip().lower().startswith(SECTIONS):
            deny(f"{path}: section \"## {heading}\" is not allowed in a brief. Only: " + ", ".join(SECTIONS) + ". "
                 "What the user meant or decided goes in their own words under \"" + HEADING + "\"; anything else "
                 "is measured fact, a boundary, or left to the agent.")
    said = said if said is not None else user_text(hook["transcript_path"])
    for quote in quotes(brief):
        pieces = [norm(p) for p in re.split(r"\.\.\.|…", quote) if norm(p)]
        if not all(piece in said for piece in pieces):
            deny(f"{path}: \"{quote[:120]}\" is not in any of the user's messages. Quote the user exactly, or ask "
                 "them through `inbox ask`. A proposal of yours they did not object to is not their words.")
