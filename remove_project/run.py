#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Remove a project from the Symphony instance's managed list.

The repo URL is sent as a query parameter, which requests percent-encodes,
because that is the shape the DELETE endpoint takes. Tickets are never changed,
and an unknown repo URL is a no-op.
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    params = json.load(sys.stdin)

    repo_url = str(params.get("repo_url") or "").strip()
    if not repo_url:
        raise ToolError("Missing required parameter: repo_url")

    response = symphony.request(
        "DELETE", "/api/v1/projects", params={"repo_url": repo_url}
    )
    json.dump(response.json(), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
