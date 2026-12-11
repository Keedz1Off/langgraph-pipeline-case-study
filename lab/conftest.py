"""Execute the actual pinned checkout, never an old installed wheel."""
import os
from pathlib import Path
import sys

TARGET = Path(os.environ["MATRIX_TARGET_LANGGRAPH"]).resolve()
for name in reversed(("checkpoint", "checkpoint-sqlite", "sdk-py", "prebuilt", "langgraph")):
    sys.path.insert(0, str(TARGET / "libs" / name))


def pytest_sessionstart(session):
    import langgraph.graph.state
    import langgraph.checkpoint.sqlite
    import langgraph.store.sqlite
    for module in (langgraph.graph.state, langgraph.checkpoint.sqlite, langgraph.store.sqlite):
        assert Path(module.__file__).resolve().is_relative_to(TARGET), module.__file__
