#!/usr/bin/env python3
"""Run every sport's end-to-end tests. Exit code 1 if any fail."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
bad = 0
for t in ("test_running.py", "test_cycling.py", "test_hyrox.py"):
    print(f"== {t}")
    bad += subprocess.run([sys.executable, os.path.join(HERE, t)]).returncode != 0
sys.exit(1 if bad else 0)
