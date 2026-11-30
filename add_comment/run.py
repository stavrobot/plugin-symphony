#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Post a human reply to a Symphony ticket."""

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
    body = symphony.require_string(params, "body")
    response = symphony.request(
        "POST",
        f"/api/v1/tickets/{quote(ticket_id, safe='')}/comments",
        json_body={"body": body},
    )
    json.dump(response.json(), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
