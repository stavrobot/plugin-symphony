#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Add a project to the Symphony instance's managed list.

An omitted name is left out of the body rather than sent as an empty string:
the API derives the label from the repo URL either way, and omitting it keeps
the request shaped like the documented minimal one.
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

    body = {"repo_url": repo_url}
    if name:
        body["name"] = name

    response = symphony.request("POST", "/api/v1/projects", json_body=body)
    json.dump(symphony.strip_project_aliases(response.json()), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
