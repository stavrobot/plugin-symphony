#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Create a Symphony ticket as a Draft."""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    params = json.load(sys.stdin)
    body = {
        "description": symphony.require_string(params, "description"),
        "title": symphony.require_string(params, "title"),
        # Always a Draft. The tool used to take a start parameter, but starting
        # runs the coding agent, so it now goes through start_ticket alone,
        # where the owner approves each ticket.
        "start": False,
    }
    for field in ("repo_url", "model"):
        value = params.get(field)
        if value is not None:
            body[field] = value

    response = symphony.request("POST", "/api/v1/tickets", json_body=body)
    json.dump(symphony.strip_ticket_aliases(response.json()), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
