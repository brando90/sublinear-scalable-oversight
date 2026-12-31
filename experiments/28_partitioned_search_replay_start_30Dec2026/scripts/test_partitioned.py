"""Require exact identity of the surviving side and the replayed probes."""
from pathlib import Path
import subprocess
import sys


def test_partitioned_receipts():
    subprocess.run([sys.executable, str(Path(__file__).with_name("verify_partition.py"))], check=True)
