#!/usr/bin/env python3
"""Groups herdr's Agents sidebar under divider rows, kept current from the server's event stream.

The sidebar shows `$section` as each entry's first row; only the first agent of a group carries it,
and an unset token makes herdr drop the row. The view sorts by `$order` alone, so this script
decides the order and therefore knows which agent is first.
"""
import fcntl
import json
import os
import select
import socket
import sys
import time

SOURCE = "user:sections"
SOCKET_PATH = os.environ.get("HERDR_SOCKET_PATH", "")
LOCK_PATH = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/tmp", "herdr-sections.lock")
NEEDS_YOU = {"blocked", "done"}
# pane.agent_status_changed needs a pane_id per subscription; pane.updated already carries status changes for every pane.
EVENTS = ["pane.created", "pane.updated", "pane.closed", "pane.exited", "pane.agent_detected"]
DEBOUNCE_S = 0.15

SECTIONS = [  # in sidebar order
    ("needs you · orchestrators", lambda a: "name" not in a and a["agent_status"] in NEEDS_YOU),
    ("orchestrators", lambda a: "name" not in a),
    ("review", lambda a: a["name"].startswith("review-")),
    ("impl", lambda a: True),
]


def request(method, params):
    with socket.socket(socket.AF_UNIX) as client:
        client.settimeout(2)
        client.connect(SOCKET_PATH)
        client.sendall((json.dumps({"id": SOURCE, "method": method, "params": params}) + "\n").encode())
        reply = json.loads(client.makefile().readline())
    if "error" in reply:
        raise RuntimeError(f"{method}: {reply['error']}")
    return reply["result"]


def section_of(agent):
    return next(label for label, belongs in SECTIONS if belongs(agent))


def within_section_key(agent):
    # Needs-you lists the latest to stop first; elsewhere sorting by recency would reshuffle on every turn.
    if section_of(agent) == SECTIONS[0][0]:
        return (-agent["state_change_seq"],)
    return (agent["workspace_id"], agent["tab_id"], agent["pane_id"])


def desired_tokens(agents):
    labels = [label for label, _ in SECTIONS]
    ordered = sorted(agents, key=lambda a: (labels.index(section_of(a)), within_section_key(a)))
    tokens, previous = {}, None
    for position, agent in enumerate(ordered):
        label = section_of(agent)
        tokens[agent["pane_id"]] = {
            "order": f"{position:04d}",
            "section": f"── {label} ──" if label != previous else None,
        }
        previous = label
    return tokens


def apply():
    agents = request("agent.list", {})["agents"]
    desired = desired_tokens(agents)
    for agent in agents:
        current = agent.get("tokens", {})
        wanted = desired[agent["pane_id"]]
        if any(current.get(name) != value for name, value in wanted.items()):
            request("pane.report_metadata", {"pane_id": agent["pane_id"], "source": SOURCE, "tokens": wanted})


def retire_role_ranking():
    """Undo what the replaced herdr-role.sh left in server memory."""
    request("agent.view.clear", {"source": "user:roles"})
    for agent in request("agent.list", {})["agents"]:
        if "rank" in agent.get("tokens", {}):
            request("pane.report_metadata", {"pane_id": agent["pane_id"], "source": "role", "tokens": {"rank": None}})


def watch():
    stream = socket.socket(socket.AF_UNIX)
    stream.connect(SOCKET_PATH)
    subscriptions = [{"type": event} for event in EVENTS]
    stream.sendall((json.dumps({"id": SOURCE, "method": "events.subscribe", "params": {"subscriptions": subscriptions}}) + "\n").encode())
    while True:
        select.select([stream], [], [])
        # a fixed window, not one reset per event: busy agents emit pane.updated continuously and would starve it
        deadline = time.monotonic() + DEBOUNCE_S
        while select.select([stream], [], [], max(0, deadline - time.monotonic()))[0]:
            if not stream.recv(1 << 16):
                return
            if time.monotonic() >= deadline:
                break
        # our own token writes come back as pane.updated; apply() is a no-op once tokens match, so the echo dies out
        apply()


def main():
    lock = open(LOCK_PATH, "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    retire_role_ranking()
    request("agent.view.set", {"source": SOURCE, "label": "sections", "sort": [{"field": {"token": "order"}, "order": "asc"}]})
    apply()
    watch()


if __name__ == "__main__":
    if not SOCKET_PATH:
        sys.exit(0)
    try:
        main()
    except (OSError, RuntimeError, ValueError) as error:
        sys.exit(f"herdr-sections: {error}")
