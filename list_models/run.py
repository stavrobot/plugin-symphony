#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""List the model aliases configured on the Symphony instance.

The API already returns the shape tools want ({"models": [...]}), so this
passes the response through unchanged rather than inventing another wrapper.
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    json.load(sys.stdin)
    response = symphony.request("GET", "/api/v1/models")
    json.dump(response.json(), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
