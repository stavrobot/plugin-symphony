"""Focused checks for the ticket comment cursor and turn-ready rule.

These are the two places where a plausible-looking implementation would still
poll wrongly: replaying old comments after a missing cursor, or treating a
notice as an agent turn that is waiting for a reply.
"""

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import symphony  # noqa: E402
from symphony import ToolError  # noqa: E402


def comment(
    comment_id: str, kind: str | None, *, author: str = "agent", body: str = ""
) -> dict:
    return {"id": comment_id, "kind": kind, "author": author, "body": body}


def test_cursor_and_turn_ready() -> None:
    comments = [
        comment("c-1", "final"),
        comment("c-2", "workspace"),
        comment("c-3", "final"),
    ]

    assert symphony.comments_after(comments, None) == comments
    assert symphony.comments_after(comments, "c-1") == comments[1:]
    assert symphony.comments_after(comments, "c-3") == []
    with pytest.raises(ToolError, match="c-missing"):
        symphony.comments_after(comments, "c-missing")

    assert symphony.turn_ready("Needs Input", [comment("c", "final")])
    assert symphony.turn_ready("QA", [comment("c", "final · model: sonnet")])
    assert symphony.turn_ready("Needs Input", [comment("c", "context: 12345 tokens")])
    assert symphony.turn_ready(
        "Needs Input", [comment("c", "context: 12345 tokens · model: sonnet")]
    )
    assert symphony.turn_ready("Needs Input", [comment("c", "error")])
    assert symphony.turn_ready("Needs Input", [comment("c", "cleanup")])
    assert symphony.turn_ready("Needs Input", [comment("c", "qa")])
    assert symphony.turn_ready(
        "Needs Input", [comment("c", "restart", body="Reply to continue.")]
    )

    assert not symphony.turn_ready("Needs Input", [])
    assert not symphony.turn_ready("In Progress", [comment("c", "final")])
    assert not symphony.turn_ready("Done", [comment("c", "final")])
    assert not symphony.turn_ready("Needs Input", [comment("c", "workspace")])
    assert not symphony.turn_ready("Needs Input", [comment("c", "attachments")])
    assert not symphony.turn_ready("Needs Input", [comment("c", "ignored")])
    assert not symphony.turn_ready(
        "Needs Input", [comment("c", "restart", body="Restarted; no reply needed.")]
    )
    assert not symphony.turn_ready(
        "Needs Input", [comment("c", "final", author="human")]
    )
