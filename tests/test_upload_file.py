"""Check that upload_file reads only from the run's input directory.

The materialised path reaches the tool as a plain string, so a path in the
output directory or outside the run must be rejected before the tool reads it
or makes a request. Newer runners separate the input and output directories;
older ones share one and only set STAVROBOT_TEMP_DIR, which must keep working.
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


def _reject(monkeypatch: pytest.MonkeyPatch, path: pathlib.Path) -> None:
    """Assert that main() refuses *path* without contacting the API."""
    monkeypatch.setattr(
        upload_file.symphony,
        "request",
        lambda *args, **kwargs: pytest.fail("request must not be made"),
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(json.dumps({"ticket_id": "SYM-1", "file": str(path)})),
    )
    with pytest.raises(symphony.ToolError, match="input directory"):
        upload_file.main()


def test_input_directory_is_used_when_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    input_dir = tmp_path / "run" / "input"
    output_dir = tmp_path / "run" / "output"
    input_dir.mkdir(parents=True)
    output_dir.mkdir()
    inside = input_dir / "input.txt"
    inside.write_text("input")
    output_file = output_dir / "output.txt"
    output_file.write_text("output")

    monkeypatch.setenv("STAVROBOT_INPUT_DIR", str(input_dir))
    monkeypatch.setenv("STAVROBOT_OUTPUT_DIR", str(output_dir))
    # An old-runner variable must not widen the check when the new one is set.
    monkeypatch.setenv("STAVROBOT_TEMP_DIR", str(tmp_path))

    assert upload_file._local_path(str(inside)) == inside.resolve()
    _reject(monkeypatch, output_file)
    _reject(monkeypatch, tmp_path / "secret.txt")

    link = input_dir / "link.txt"
    link.symlink_to(tmp_path / "secret.txt")
    _reject(monkeypatch, link)


def test_temp_directory_is_the_fallback_for_old_runners(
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

    monkeypatch.delenv("STAVROBOT_INPUT_DIR", raising=False)
    monkeypatch.delenv("STAVROBOT_OUTPUT_DIR", raising=False)
    monkeypatch.setenv("STAVROBOT_TEMP_DIR", str(run_dir))

    assert upload_file._local_path(str(inside)) == inside.resolve()
    _reject(monkeypatch, link)
    _reject(monkeypatch, outside)
