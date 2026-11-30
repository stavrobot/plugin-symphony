"""Checks for download_file's local file naming.

The download endpoint returns bytes only, so the local name comes from the
stored name. These cover the two ways it can go wrong: a crafted name escaping
the run's directory, and a non-Symphony name being truncated at a guessed
prefix instead of kept whole.
"""

import importlib.util
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

_spec = importlib.util.spec_from_file_location(
    "download_file_run", ROOT / "download_file" / "run.py"
)
download_file = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(download_file)


def test_filename_recovers_the_original_name():
    assert download_file._filename("3f9a2b1c4d5e6f70-spec.pdf") == "spec.pdf"


def test_filename_keeps_only_the_basename():
    assert download_file._filename("3f9a2b1c4d5e6f70-../../etc/passwd") == "passwd"
    assert download_file._filename(r"3f9a2b1c4d5e6f70-..\secret.txt") == "secret.txt"


def test_filename_falls_back_to_the_whole_stored_name():
    assert (
        download_file._filename("not-a-symphony-name.txt") == "not-a-symphony-name.txt"
    )
