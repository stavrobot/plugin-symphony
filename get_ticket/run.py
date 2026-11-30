#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Return a ticket detail without its raw comments, with polling helpers."""

import json
import pathlib
import sys
from urllib.parse import quote

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    params = json.load(sys.stdin)
    ticket_id = symphony.require_string(params, "ticket_id")
    after_comment_id = params.get("after_comment_id")

    response = symphony.request("GET", f"/api/v1/tickets/{quote(ticket_id, safe='')}")
    ticket = response.json()
    comments = ticket["comments"]
    new_comments = symphony.comments_after(comments, after_comment_id)

    output = symphony.strip_ticket_aliases(
        {key: value for key, value in ticket.items() if key != "comments"}
    )
    output["new_comments"] = new_comments
    output["last_comment_id"] = comments[-1]["id"] if comments else None
    output["turn_ready"] = symphony.turn_ready(ticket["state"], new_comments)
    json.dump(output, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
