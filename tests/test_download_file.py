"""Checks for download_file's local file naming and destination.

The download endpoint returns bytes only, so the local name comes from the
stored name. These cover the ways it can go wrong: a crafted name escaping the
run's directory, a non-Symphony name being truncated at a guessed prefix
instead of kept whole, and the file being written somewhere the runner does not
return.
"""

import importlib.util
import io
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "download_file_run", ROOT / "download_file" / "run.py"
)
download_file = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(download_file)

_STORED_NAME = "3f9a2b1c4d5e6f70-spec.pdf"


class _Response:
    content = b"payload"


def _download(monkeypatch: pytest.MonkeyPatch, name: str = _STORED_NAME) -> dict:
    """Run main() against a canned response and return its JSON output."""
    monkeypatch.setattr(
        download_file.symphony, "request", lambda *args, **kwargs: _Response()
    )
    monkeypatch.setattr(
        sys,
        "stdin",
        io.StringIO(json.dumps({"ticket_id": "SYM-1", "name": name})),
    )
    stdout = io.StringIO()
    monkeypatch.setattr(sys, "stdout", stdout)
    download_file.main()
    return json.loads(stdout.getvalue())


def test_filename_recovers_the_original_name():
    assert download_file._filename("3f9a2b1c4d5e6f70-spec.pdf") == "spec.pdf"


def test_filename_keeps_only_the_basename():
    assert download_file._filename("3f9a2b1c4d5e6f70-../../etc/passwd") == "passwd"
    assert download_file._filename(r"3f9a2b1c4d5e6f70-..\secret.txt") == "secret.txt"


def test_filename_falls_back_to_the_whole_stored_name():
    assert (
        download_file._filename("not-a-symphony-name.txt") == "not-a-symphony-name.txt"
    )


def test_writes_to_the_output_directory_when_set(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    input_dir = tmp_path / "run" / "input"
    output_dir = tmp_path / "run" / "output"
    input_dir.mkdir(parents=True)
    output_dir.mkdir()

    monkeypatch.setenv("STAVROBOT_INPUT_DIR", str(input_dir))
    monkeypatch.setenv("STAVROBOT_OUTPUT_DIR", str(output_dir))
    monkeypatch.setenv("STAVROBOT_TEMP_DIR", str(tmp_path))

    assert _download(monkeypatch) == {"file": "spec.pdf", "size": len(b"payload")}
    assert (output_dir / "spec.pdf").read_bytes() == b"payload"
    assert list(input_dir.iterdir()) == []


def test_writes_to_the_temp_directory_on_old_runners(
    monkeypatch: pytest.MonkeyPatch, tmp_path: pathlib.Path
) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()

    monkeypatch.delenv("STAVROBOT_INPUT_DIR", raising=False)
    monkeypatch.delenv("STAVROBOT_OUTPUT_DIR", raising=False)
    monkeypatch.setenv("STAVROBOT_TEMP_DIR", str(run_dir))

    assert _download(monkeypatch) == {"file": "spec.pdf", "size": len(b"payload")}
    assert (run_dir / "spec.pdf").read_bytes() == b"payload"
