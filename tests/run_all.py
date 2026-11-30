#!/usr/bin/env python3
"""Run the Pontalk end-to-end suite.

    python3 tests/run_all.py            # whole suite
    python3 tests/run_all.py -k quiz    # any extra args go to pytest

Starts a local static http server on the repo root (a free port on 127.0.0.1),
points the tests at it via PONTALK_BASE_URL, runs pytest, and stops the server.
Requires: pip install playwright pytest && python -m playwright install chromium
"""
import os
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pytest  # noqa: E402

from conftest import start_server  # noqa: E402


def main(argv):
    srv, url = start_server()
    os.environ["PONTALK_BASE_URL"] = url
    print(f"Serving {HERE.parent} at {url}")
    try:
        return pytest.main([str(HERE), "-p", "no:cacheprovider", "-ra",
                            f"--junitxml={HERE / 'results.xml'}", *argv])
    finally:
        srv.shutdown()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
