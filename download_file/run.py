#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

"""Download one file attached to a Symphony ticket into the run's output directory.

The download endpoint returns the file's bytes but not its metadata, so the
local name is derived from the stored name: Symphony prefixes the sanitised
original name with 16 hex characters and a hyphen. Stripping that prefix
recovers the sanitised name, but characters the server replaced (spaces become
underscores) cannot be restored; a name that does not match falls back to the
stored name rather than guessing. Either way only the last path component is
used, so a crafted name cannot write outside the run's directory.
"""

import json
import os
import pathlib
import re
import sys
from urllib.parse import quote

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import symphony
from symphony import ToolError

# Symphony's stored_file_name builds "<16 hex>-<sanitised original name>".
# Match it in full so a stored name that merely contains a dash is left alone.
_STORED_PREFIX = re.compile(r"[0-9a-f]{16}-(.+)")


def _safe_filename(name: str) -> str | None:
    """Return *name* as one safe path component, or None if nothing usable is left."""
    candidate = name.replace("\\", "/").rsplit("/", 1)[-1].replace("\x00", "").strip()
    if candidate in {"", ".", ".."}:
        return None
    return candidate


def _filename(stored_name: str) -> str:
    """Recover the uploader's name from Symphony's stored name, safely."""
    match = _STORED_PREFIX.fullmatch(stored_name)
    original_name = match.group(1) if match else stored_name
    filename = _safe_filename(original_name) or _safe_filename(stored_name)
    if filename is None:
        raise ToolError(
            f"The API returned a file name that cannot be used: {stored_name!r}."
        )
    return filename


def main() -> None:
    params = json.load(sys.stdin)

    ticket_id = str(params.get("ticket_id") or "").strip()
    if not ticket_id:
        raise ToolError("Missing required parameter: ticket_id")
    stored_name = str(params.get("name") or "").strip()
    if not stored_name:
        raise ToolError("Missing required parameter: name")

    # The name is a single path segment, so every reserved character in it must
    # be percent-encoded; a bare '/' would otherwise become another segment.
    path = (
        f"/api/v1/tickets/{quote(ticket_id, safe='')}/files/"
        f"{quote(stored_name, safe='')}"
    )
    response = symphony.request("GET", path)
    content = response.content

    # Stavrobot does not transport a run's files when they exceed 25 MB, so
    # failing here is clearer than writing a file the caller will never receive.
    if len(content) > 25 * 1024 * 1024:
        raise ToolError(
            "The file is larger than 25 MB, so Stavrobot would not deliver it; "
            "no file was written."
        )

    filename = _filename(stored_name)
    # Older runners only have one per-run directory, which STAVROBOT_TEMP_DIR
    # names; newer ones scan STAVROBOT_OUTPUT_DIR for files to return.
    output_dir = pathlib.Path(
        os.environ.get("STAVROBOT_OUTPUT_DIR") or os.environ["STAVROBOT_TEMP_DIR"]
    )
    (output_dir / filename).write_bytes(content)
    json.dump({"file": filename, "size": len(content)}, sys.stdout)


if __name__ == "__main__":
    try:
        main()
    except ToolError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)
