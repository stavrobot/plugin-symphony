#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Apply a state action to a Symphony ticket."""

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
    action = symphony.validate_choice(
        "action", symphony.require_string(params, "action"), symphony.TICKET_ACTIONS
    )
    response = symphony.request(
        "POST",
        f"/api/v1/tickets/{quote(ticket_id, safe='')}/actions",
        json_body={"action": action},
    )
    json.dump(symphony.strip_ticket_aliases(response.json()), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
