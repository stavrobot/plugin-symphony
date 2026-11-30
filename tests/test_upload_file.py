"""Check that upload_file refuses to read outside the run's temp directory.

A file inside the directory is accepted, but a symlink inside it that resolves
elsewhere must be rejected before the tool reads it or makes a request.
"""

import importlib.util
import io
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import symphony  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "upload_file_run", ROOT / "upload_file" / "run.py"
)
upload_file = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(upload_file)


def test_local_path_accepts_inside_and_rejects_symlink_outside(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    inside = run_dir / "input.txt"
    inside.write_text("input")
    outside = tmp_path / "secret.txt"
    outside.write_text("secret")
    link = run_dir / "link.txt"
    link.symlink_to(outside)

    monkeypatch.setenv("STAVROBOT_TEMP_DIR", str(run_dir))
    assert upload_file._local_path(str(inside)) == inside.resolve()

    monkeypatch.setattr(
        upload_file.symphony,
        "request",
        lambda *args, **kwargs: pytest.fail("request must not be made"),
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(json.dumps({"ticket_id": "SYM-1", "file": str(link)})),
    )
    with pytest.raises(symphony.ToolError, match="temporary directory"):
        upload_file.main()
