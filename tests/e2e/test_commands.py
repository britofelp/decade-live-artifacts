"""The commands of the README, as typed: run the months of an invented person, then open the page they made."""

import os
import subprocess
import sys

from tests.helpers.builders import FIX

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_run_the_months_and_open_the_page(page, tmp_path):
    here = [
        "--runs-root",
        str(tmp_path / "runs"),
        "--export-dir",
        FIX,
        "--model",
        "fake:" + os.path.join(FIX, "model_replies.json"),
    ]
    run = subprocess.run(  # noqa: S603 - our own command
        [sys.executable, "-m", "cashflow", "--user", "1", "--all-cuts", *here],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert run.returncode == 0, run.stderr
    assert run.stdout.count("\ncut ") + run.stdout.startswith("cut ") == 3  # January to March

    server = subprocess.Popen(  # noqa: S603 - our own command
        [sys.executable, "-m", "cashflow.web.server", "--port", "0", *here],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        address = server.stdout.readline().split()[0]
        page.open(address + "/")
        page.click("Use the analysis as a user")
        page.click("U1")
        page.wait("location.pathname === '/app'")
        page.wait_text("Income", "#fluxo")
        assert page.js("document.getElementById('month').options.length") == 3
    finally:
        server.terminate()
        server.wait(10)
        server.stdout.close()
