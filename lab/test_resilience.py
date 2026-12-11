"""Fault scheduling in our synthetic host; NOT a third-party exploit suite."""

import json
import os
import queue
import sqlite3
import subprocess
import sys
import sysconfig
import threading
import time
from pathlib import Path
from uuid import uuid4

import pytest
from langgraph.store.sqlite import SqliteStore

from local_host import LocalHost, Principal, action_digest
from test_controls import no_network  # noqa: F401 - shared local guard

ACTION = {"operation": "record_demo", "record": "synthetic-only"}
ALICE = Principal("tenant-one", "alice", True)


def retain(name, data):
    directory = Path(os.environ["LG_RESILIENCE_EVIDENCE"])
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{name}-{uuid4().hex}.json"
    target.write_text(json.dumps({**data, "test_id": os.environ.get("PYTEST_CURRENT_TEST", "")}, indent=2), encoding="utf-8")


class OwnedChild:
    """Only this object's newly spawned process may be terminated."""

    def __init__(self, request):
        env = dict(os.environ)
        env.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false")
        # Windows venv python.exe can be a redirector with a different child PID.
        # Launch the base interpreter directly, adding this environment's packages.
        # The handle we kill must be the interpreter emitting the phase marker.
        worker = Path(__file__).with_name("resilience_worker.py")
        bootstrap = (
            "import runpy,site,sys;site.addsitedir(sys.argv[1]);"
            "sys.path.insert(0,sys.argv[2]);runpy.run_path(sys.argv[3],run_name='__main__')"
        )
        self.process = subprocess.Popen(
            [
                sys._base_executable,
                "-c",
                bootstrap,
                sysconfig.get_path("purelib"),
                str(worker.parent),
                str(worker),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self.events = []
        self.stderr = []
        self.mailbox = queue.Queue()

        def read_stdout():
            try:
                for line in self.process.stdout:
                    value = json.loads(line)
                    if value.get("pid") != self.process.pid:
                        raise AssertionError(
                            "Worker PID differs from owned Popen handle"
                        )
                    self.events.append(value)
                    self.mailbox.put(value)
            except Exception as exc:
                self.mailbox.put({"event": "reader_error", "error": str(exc)})
            finally:
                self.mailbox.put({"event": "eof"})

        def read_stderr():
            self.stderr.extend(self.process.stderr.readlines())

        self.readers = [
            threading.Thread(target=read_stdout, daemon=True),
            threading.Thread(target=read_stderr, daemon=True),
        ]
        for reader in self.readers:
            reader.start()
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()

    def until(self, event, phase=None, timeout=35):
        deadline = time.monotonic() + timeout
        while True:
            item = self.mailbox.get(timeout=max(0.01, deadline - time.monotonic()))
            if item["event"] == event and (phase is None or item.get("phase") == phase):
                return item
            if item["event"] in {"worker_error", "reader_error", "eof"}:
                raise AssertionError(
                    {
                        "wanted": [event, phase],
                        "event": item,
                        "events": self.events,
                        "stderr": self.stderr,
                    }
                )

    def release(self):
        self.process.stdin.write('{"command":"continue"}\n')
        self.process.stdin.flush()

    def finish(self):
        self.until("completed")
        code = self.process.wait(timeout=20)
        for reader in self.readers:
            reader.join(timeout=2)
        assert code == 0, self.result()

    def terminate(self):
        assert self.process.poll() is None, "child must still be paused"
        self.process.kill()  # The Popen handle belongs only to our test worker.
        code = self.process.wait(timeout=20)
        for reader in self.readers:
            reader.join(timeout=2)
        assert code != 0, "expected abnormal exit"
        return code

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
            self.process.wait(timeout=20)
        for reader in self.readers:
            reader.join(timeout=2)
        for stream in [self.process.stdin, self.process.stdout, self.process.stderr]:
            stream.close()

    def result(self):
        return {
            "pid": self.process.pid,
            "exit_code": self.process.poll(),
            "events": self.events,
            "stderr": "".join(self.stderr),
        }


def observe(root, handle, subject="alice"):
    principal = Principal("tenant-one", subject, True)
    with SqliteStore.from_conn_string(str(root / "notes.sqlite")) as store:
        store.setup()
        host = LocalHost(root, "sqlite", store=store)
        try:
            snapshot = host.state(principal, handle, "action")
            status = host.db.execute(
                "SELECT status FROM threads WHERE handle=?", (handle,)
            ).fetchone()[0]
            effect_count = host.db.execute(
                "SELECT count(*) FROM effects WHERE handle=?", (handle,)
            ).fetchone()[0]
            note = host.get_note(principal, "note")
            result = {
                "status": status,
                "effect_count": effect_count,
                "graph_next": list(snapshot.next),
                "graph_values": snapshot.values,
                "note": note.value if note else None,
                "integrity": {},
                "sqlite_settings": {},
            }
        finally:
            host.close()
    for name in ["host.sqlite", "notes.sqlite", "checkpoints.sqlite"]:
        with sqlite3.connect(root / name) as connection:
            result["integrity"][name] = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]
            result["sqlite_settings"][name] = {
                "journal_mode": connection.execute("PRAGMA journal_mode").fetchone()[0],
                "synchronous": connection.execute("PRAGMA synchronous").fetchone()[0],
            }
    return result


def killed_at(root, phase):
    child = OwnedChild(
        {
            "root": str(root.resolve()),
            "mode": "create_and_decide",
            "stop_at": phase,
            "approved": True,
        }
    )
    try:
        marker = child.until("phase", phase)
        child.terminate()
        result = {
            "stop_point": phase,
            "marker": marker,
            "worker": child.result(),
            "handle": marker["handle"],
            "after": observe(root, marker["handle"]),
        }
        retain("crash-" + phase, result)
        return result
    except BaseException as exc:
        retain(
            "crash-controller-error",
            {"phase": phase, "error": repr(exc), "worker": child.result()},
        )
        raise
    finally:
        child.close()


@pytest.mark.parametrize(
    "phase,status,effects",
    [
        ("pending_saved", "pending", 0),
        ("before_action_commit", "pending", 0),
        ("after_action_commit", "approved", 1),
    ],
)
def test_killed_process_sqlite_commit_boundaries(tmp_path, phase, status, effects):
    result = killed_at(tmp_path, phase)
    assert set(result["after"]["integrity"].values()) == {"ok"}
    assert result["after"]["status"] == status
    assert result["after"]["effect_count"] == effects
    assert result["after"]["note"] == {"text": "SYNTHETIC-PERSISTED"}
    assert result["marker"]["host_transaction"] is (phase == "before_action_commit")


def test_retry_after_kill_before_commit_completes_one_dummy_effect(tmp_path):
    result = killed_at(tmp_path, "before_action_commit")
    host = LocalHost(tmp_path, "sqlite")
    try:
        output = host.decide(
            ALICE, result["handle"], approved=True, digest=action_digest(ACTION)
        )
        assert output["outcome"] == "approved"
        assert host.effect_count() == 1
        assert host.state(ALICE, result["handle"], "action").next == ()
        retain(
            "retry-after-uncommitted-kill",
            {"outcome": output["outcome"], "effects": host.effect_count()},
        )
    finally:
        host.close()


def test_terminal_host_status_has_terminal_graph_after_crash(tmp_path):
    """Desired application consistency invariant; retain an honest failure."""
    result = killed_at(tmp_path, "after_action_commit")
    assert result["after"]["status"] == "approved"
    assert result["after"]["effect_count"] == 1
    assert result["after"]["graph_next"] == [], (
        "Synthetic host committed its ledger but the graph did not finish: "
        f"{result['after']}"
    )


def seed(root, subjects):
    host = LocalHost(root, "sqlite")
    try:
        handles = []
        for subject in subjects:
            principal = Principal("tenant-one", subject, True)
            handle = host.new_thread(principal, "action", ACTION)
            host.request_action(principal, handle)
            handles.append(handle)
        return handles
    finally:
        host.close()


def overlapping_decisions(root, decisions, same_action=True):
    # Schema creation is fixture setup, outside the controlled decision race.
    # Concurrent workers must reach the decision barrier, rather than race the
    # store's initial migration INSERT before the subject under test is reached.
    with SqliteStore.from_conn_string(str(root / "notes.sqlite")) as store:
        store.setup()
    subjects = ["alice", "alice"] if same_action else ["alice", "bob"]
    handles = seed(root, ["alice"] if same_action else subjects)
    if same_action:
        handles = handles * 2
    workers = [
        OwnedChild(
            {
                "root": str(root.resolve()),
                "mode": "decide",
                "handle": handle,
                "subject": subject,
                "approved": decision,
                "stop_at": "decision_validated",
            }
        )
        for handle, subject, decision in zip(handles, subjects, decisions, strict=True)
    ]
    try:
        for worker in workers:
            worker.until("ready")
        for worker in workers:
            worker.release()
        # Both nodes must have valid decisions before either may write the ledger.
        # Commit A then B chooses an explicit interleaving, not a load test.
        for worker in workers:
            worker.until("phase", "decision_validated")
        for worker in workers:
            worker.release()
            worker.finish()
        result = {
            "decisions": decisions,
            "same_action": same_action,
            "schedule": "both reach validated decision; commit worker A then worker B",
            "workers": [worker.result() for worker in workers],
            "after": [
                observe(root, handle, subject)
                for handle, subject in zip(handles, subjects, strict=True)
            ],
        }
        result["effect_attempts"] = sum(
            event.get("phase") == "effect_attempt"
            for worker in workers
            for event in worker.events
        )
        retain("parallel-decisions", result)
        return result
    except BaseException as exc:
        retain(
            "parallel-controller-error",
            {"error": repr(exc), "workers": [w.result() for w in workers]},
        )
        raise
    finally:
        for worker in workers:
            worker.close()


def test_overlapping_approvals_keep_one_sql_effect_row(tmp_path):
    result = overlapping_decisions(tmp_path, [True, True])
    assert result["after"][0]["effect_count"] == 1
    assert result["after"][0]["status"] == "approved"


def test_overlapping_approvals_attempt_effect_only_once(tmp_path):
    """Desired stronger invariant; a unique row alone does not establish it."""
    result = overlapping_decisions(tmp_path, [True, True])
    assert result["effect_attempts"] == 1, result


def test_overlapping_opposite_decisions_keep_ledger_consistent(tmp_path):
    result = overlapping_decisions(tmp_path, [True, False])
    after = result["after"][0]
    assert not (after["status"] == "denied" and after["effect_count"] != 0), result


def test_overlapping_approvals_for_distinct_actions_are_separate(tmp_path):
    result = overlapping_decisions(tmp_path, [True, True], same_action=False)
    assert [state["effect_count"] for state in result["after"]] == [1, 1]
    assert [state["status"] for state in result["after"]] == ["approved", "approved"]
