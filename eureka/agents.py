import json
import sqlite3
from pathlib import Path
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, RetryPolicy, interrupt

from . import evidence
from .discovery import design, propose


class Memory(TypedDict, total=False):
    gap: dict
    searches: list[dict]
    findings: list[dict]
    history: list[str]
    literature: list[dict]
    papers: list[dict]
    proposal: dict
    critique: list[str]
    verified: bool
    plan: dict
    decision: str
    report: str


def workflow(idx, path="state/agents.db"):
    k = idx.k
    graph = StateGraph(Memory)

    def literature(s):
        g = s["gap"]
        hits, searches = evidence.literature(idx, g)
        return dict(literature=hits, searches=searches)

    def knowledge(s):
        g = s["gap"]
        ranked = {row["id"]: i for i, row in enumerate(s["literature"])}
        ids = sorted(
            dict.fromkeys(sum(g["evidence"], []) + g["overlap"]),
            key=lambda pid: ranked.get(pid, 100),
        )

        return dict(
            papers=[
                dict(id=i, title=k.p[i].title, url=k.p[i].url, year=k.p[i].year)
                for i in ids
            ]
        )

    def discover(s):
        g = s["gap"]
        actual = [
            {p for p, t in k.topics.items() if term in t}
            for term in (g["method"], g["task"])
        ]
        joint = actual[0] & actual[1]
        if len(joint) > 1 or set(g["overlap"]) != joint:
            raise ValueError("Coverage changed. Recompute candidates.")
        if not all(g["evidence"]) or not all(
            set(records) <= group for records, group in zip(g["evidence"], actual)
        ):
            raise ValueError("Insufficient evidence")
        return dict(gap=g)

    def hypothesize(s):
        return dict(proposal=propose(s["gap"]))

    def critic(s):
        return dict(
            critique=[
                s["proposal"]["limitations"],
                "Check for negative results, aliases and prior studies outside this snapshot.",
            ]
            + (
                ["Screen the existing joint paper first."]
                if s["gap"]["overlap"]
                else []
            )
        )

    def verify(s):
        items = evidence.evidence(k, s)
        proposal = dict(s["proposal"])
        if items:
            conflicting = [
                x["paper"]
                for x in items
                if isinstance(x["entailment"], dict)
                and x["entailment"]["label"] == "contradiction"
            ]
            proposal["conflicts"] = (
                "Potential counterevidence in "
                + ", ".join(conflicting)
                + ". Review the excerpts and protocols."
                if conflicting
                else "No contradiction flagged in screened excerpts. Full evidence coverage unknown."
            )
        return dict(
            findings=items,
            proposal=proposal,
            verified=all(
                k.p[r["id"]].title == r["excerpt"] and k.p[r["id"]].url == r["url"]
                for r in s["literature"]
            )
            and all(
                k.p[r["id"]].url == r["url"] and k.p[r["id"]].title == r["title"]
                for r in s["papers"]
            ),
        )

    def experiment(s):
        return dict(plan=design(s["gap"]))

    def report(s):
        if not s["verified"]:
            raise ValueError("Citation mismatch")
        ok = interrupt(
            {"question": "Approve proposal for report export?", "plan": s["plan"]}
        )
        if not ok:
            return dict(decision="declined", report="")
        p = s["proposal"]
        lines = [
            "# EUREKA | Unvalidated proposal",
            p["question"],
            p["hypothesis"],
            p["rationale"],
            p["conflicts"],
            *s["critique"],
            "## Protocol",
            "```json",
            json.dumps(s["plan"], indent=2),
            "```",
            "Verify the dataset release, freeze masks, train both arms for each seed and retain raw metrics.",
            "## Background only. Title and URL checked, entailment unknown.",
        ]
        for finding in s.get("findings", []):
            lines.append(
                f"Unverified model assessment {finding['entailment']} | {finding['paper']} | {finding['excerpt']} | {finding['url']}"
            )
        for x in s["papers"]:
            lines.append(f"{x['id']} | {x['year']} | {x['title']} | {x['url']}")
        return dict(decision="approved", report="\n\n".join(lines))

    last = START
    for name, fn in zip(
        [
            "Literature review",
            "Knowledge graph",
            "Gap discovery",
            "Hypothesis generation",
            "Scientific critic",
            "Citation verification",
            "Experiment design",
            "Research report",
        ],
        [
            literature,
            knowledge,
            discover,
            hypothesize,
            critic,
            verify,
            experiment,
            report,
        ],
    ):

        def node(state: Memory, fn=fn, name=name):
            return {**fn(state), "history": [*state.get("history", []), name]}

        graph.add_node(
            name,
            node,
            retry_policy=RetryPolicy(
                max_attempts=2, retry_on=(TimeoutError, ConnectionError)
            ),
        )
        graph.add_edge(last, name)
        last = name
    graph.add_edge(last, END)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return graph.compile(
        checkpointer=SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    )


def execute(flow, thread, gap=None, approve=None, recover=False):
    cfg = {"configurable": {"thread_id": thread}, "recursion_limit": 12}
    checkpoint = flow.get_state(cfg) if recover else None
    if checkpoint and (checkpoint.values or checkpoint.next):
        # Resuming an interrupt requires an explicit human decision.
        if checkpoint.next and not any(task.interrupts for task in checkpoint.tasks):
            flow.invoke(None, cfg)
    elif gap is not None:
        flow.invoke({"gap": gap}, cfg)
    elif approve is not None:
        if not any(task.interrupts for task in flow.get_state(cfg).tasks):
            raise ValueError("No pending review")
        flow.invoke(Command(resume=approve), cfg)
    state = flow.get_state(cfg)
    return dict(state.values, pending=bool(state.next), thread=thread)
