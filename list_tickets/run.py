#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""List Symphony ticket summaries, optionally filtered by state or update time."""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    params = json.load(sys.stdin)

    query = {}
    state = params.get("state")
    if state is not None:
        query["state"] = symphony.validate_choice(
            "state", state, symphony.TICKET_STATES
        )
    updated_since = params.get("updated_since")
    if updated_since is not None:
        query["updated_since"] = updated_since

    response = symphony.request("GET", "/api/v1/tickets", params=query or None)
    tickets = response.json()["tickets"]
    json.dump(
        {"tickets": [symphony.strip_ticket_aliases(ticket) for ticket in tickets]},
        sys.stdout,
    )


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
