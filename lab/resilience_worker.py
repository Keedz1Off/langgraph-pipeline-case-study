"""Owned subprocess protocol; synthetic data, no real action or network."""

import json
import os
import socket
import sys
from contextlib import ExitStack
from pathlib import Path

from langgraph.store.sqlite import SqliteStore

from instrumented_host import InstrumentedHost
from local_host import Principal, action_digest

ACTION = {"operation": "record_demo", "record": "synthetic-only"}


def emit(event, **data):
    print(json.dumps({"event": event, "pid": os.getpid(), **data}), flush=True)


def await_go():
    command = json.loads(sys.stdin.readline())
    if command != {"command": "continue"}:
        raise ValueError("unexpected test controller command")


def deny_network(*args, **kwargs):
    raise AssertionError("Network disabled in synthetic worker")


def main():
    socket.create_connection = deny_network
    socket.socket.connect = deny_network
    request = json.loads(sys.stdin.readline())
    root = Path(request["root"]).resolve()
    root.mkdir(parents=True, exist_ok=True)
    principal = Principal("tenant-one", request.get("subject", "alice"), True)
    host = None

    def hook(phase, state, approved):
        emit(
            "phase",
            phase=phase,
            handle=state["handle"],
            approved=approved,
            host_transaction=host.db.in_transaction,
        )
        if phase == request.get("stop_at"):
            await_go()

    with ExitStack() as stack:
        store = stack.enter_context(
            SqliteStore.from_conn_string(str(root / "notes.sqlite"))
        )
        store.setup()
        host = InstrumentedHost(root, hook, store=store)
        stack.callback(host.close)
        if request["mode"] == "create_and_decide":
            host.put_note(principal, "note", "SYNTHETIC-PERSISTED")
            handle = host.new_thread(principal, "action", ACTION)
            output = host.request_action(principal, handle)
            assert len(output["__interrupt__"]) == 1
            hook("pending_saved", {"handle": handle}, None)
        elif request["mode"] == "decide":
            handle = request["handle"]
            emit("ready", handle=handle)
            await_go()
        else:
            raise ValueError(request["mode"])
        output = host.decide(
            principal,
            handle,
            approved=request.get("approved", True),
            digest=action_digest(ACTION),
        )
        result = {"handle": handle, "outcome": output.get("outcome")}
    emit("completed", **result)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        emit("worker_error", error_type=type(exc).__name__, error=str(exc))
        raise
