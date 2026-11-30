#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Edit a Draft Symphony ticket and clear selected fields."""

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

    body = {}
    for field in symphony.EDITABLE_FIELDS:
        value = params.get(field)
        if value is not None:
            body[field] = value

    clear_fields = params.get("clear_fields", [])
    if not isinstance(clear_fields, list) or not all(
        isinstance(field, str) for field in clear_fields
    ):
        raise ToolError("'clear_fields' must be an array of field names.")
    unknown = [field for field in clear_fields if field not in symphony.EDITABLE_FIELDS]
    if unknown:
        raise ToolError(
            "'clear_fields' may only contain: "
            + ", ".join(symphony.EDITABLE_FIELDS)
            + "."
        )
    overlap = sorted(set(body) & set(clear_fields))
    if overlap:
        raise ToolError(
            "A field cannot be both set and cleared: " + ", ".join(overlap) + "."
        )
    for field in clear_fields:
        body[field] = None

    if not body:
        raise ToolError("Provide at least one field to set or clear.")

    response = symphony.request(
        "PATCH",
        f"/api/v1/tickets/{quote(ticket_id, safe='')}",
        json_body=body,
    )
    json.dump(symphony.strip_ticket_aliases(response.json()), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
