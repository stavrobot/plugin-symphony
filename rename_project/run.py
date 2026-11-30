#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Rename a managed project's display label.

The repo URL identifies the entry and never changes, and tickets that already
use it are not touched; the API only rewrites the label.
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
    name = str(params.get("name") or "").strip()
    if not name:
        raise ToolError("Missing required parameter: name")

    response = symphony.request(
        "PATCH", "/api/v1/projects", json_body={"repo_url": repo_url, "name": name}
    )
    json.dump(symphony.strip_project_aliases(response.json()), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
