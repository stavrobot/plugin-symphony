#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""List the projects (repositories) managed on the Symphony instance.

The API returns {"projects": [...]}, but each entry also carries the deprecated
'url' alias next to 'repo_url', so the entries are passed through the shared
alias stripper. Tickets store their own repository string, so this list is a
convenience rather than a constraint.
"""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def main() -> None:
    json.load(sys.stdin)
    response = symphony.request("GET", "/api/v1/projects")
    projects = response.json()["projects"]
    json.dump(
        {"projects": [symphony.strip_project_aliases(project) for project in projects]},
        sys.stdout,
    )


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
