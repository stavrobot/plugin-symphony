#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Upload one file to a Draft Symphony ticket's description.

The API takes the file's raw bytes with the name in the query string, not a
multipart form, so the shared request helper's raw_body path is used. Only a
Draft accepts files: once the ticket starts, the description has already gone
to the agent, and the API answers 409.
"""

import json
import os
import pathlib
import sys
from urllib.parse import quote

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError


def _local_path(value: str) -> pathlib.Path:
    """Resolve a materialised input file and keep it inside the run's input directory.

    Runners that have separate input and output directories write file
    parameters into STAVROBOT_INPUT_DIR; older ones share one directory and only
    set STAVROBOT_TEMP_DIR, so that is the fallback. The path reaches the tool
    as a plain string, so without this containment check a caller could ask the
    tool to read config.json, which holds the API token, and send it to the
    tracker.
    """
    input_dir = pathlib.Path(
        os.environ.get("STAVROBOT_INPUT_DIR") or os.environ["STAVROBOT_TEMP_DIR"]
    ).resolve()
    path = pathlib.Path(value).resolve()
    if not path.is_relative_to(input_dir):
        raise ToolError("The file must be inside the run's input directory.")
    return path


def main() -> None:
    params = json.load(sys.stdin)

    ticket_id = str(params.get("ticket_id") or "").strip()
    if not ticket_id:
        raise ToolError("Missing required parameter: ticket_id")
    file_value = str(params.get("file") or "")
    if not file_value.strip():
        raise ToolError("Missing required parameter: file")

    path = _local_path(file_value)
    try:
        content = path.read_bytes()
    except OSError as err:
        raise ToolError(f"Could not read {path.name}: {err.strerror or err}.") from None

    # The uploaded name defaults to the name the caller supplied, not the
    # resolved path's name, so a symlink does not silently rename the upload.
    name = str(params.get("name") or "").strip() or pathlib.Path(file_value).name

    response = symphony.request(
        "POST",
        f"/api/v1/tickets/{quote(ticket_id, safe='')}/files",
        params={"name": name},
        raw_body=content,
    )
    json.dump(response.json(), sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
