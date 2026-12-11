"""Test-only hooks around the synthetic host's own SQL effects.

The upstream library is unchanged. Hooks pause an owned application node, not
a LangGraph internal function. Pauses deliberately select a test schedule.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from local_host import ActionState, Decision, LocalHost


class InstrumentedHost(LocalHost):
    def __init__(self, root, hook, store=None):
        self.test_hook = hook
        super().__init__(root, "sqlite", store=store)

    def _action_graph(self):
        def approval(state: ActionState):
            answer = interrupt(
                {"action": state["action"], "action_digest": state["action_digest"]},
                response_schema=Decision,
            )
            if answer.action_digest != state["action_digest"]:
                raise ValueError("action binding mismatch")
            self.test_hook("decision_validated", state, answer.approved)
            if answer.approved is not True:
                self.db.execute(
                    "UPDATE threads SET status='denied' WHERE handle=?",
                    (state["handle"],),
                )
                self.test_hook("before_action_commit", state, False)
                self.db.commit()
                self.test_hook("after_action_commit", state, False)
                return {"outcome": "denied"}
            self.test_hook("effect_attempt", state, True)
            self.db.execute(
                "INSERT OR IGNORE INTO effects(handle,digest) VALUES(?,?)",
                (state["handle"], state["action_digest"]),
            )
            self.db.execute(
                "UPDATE threads SET status='approved' WHERE handle=?",
                (state["handle"],),
            )
            self.test_hook("before_action_commit", state, True)
            self.db.commit()
            self.test_hook("after_action_commit", state, True)
            return {"outcome": "approved"}

        builder = StateGraph(ActionState)
        builder.add_node("approval", approval)
        builder.add_edge(START, "approval")
        builder.add_edge("approval", END)
        return builder.compile(checkpointer=self.saver)
