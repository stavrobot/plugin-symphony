#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Return the Symphony agent API guide as Markdown.

The guide is the authority on every endpoint, field and error shape, and
Symphony serves it without authentication. Fetching it through the same
request helper as the rest of the plugin keeps the base URL handling and
transport-error messages in one place.
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    json.load(sys.stdin)
    response = symphony.request("GET", "/api/v1")
    json.dump({"guide": response.text}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
