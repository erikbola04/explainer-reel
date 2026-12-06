#!/usr/bin/env python3
"""One-time setup: creates the virtual environment (~/.claude/venvs/explainer-reel) and installs the requirements.
Run with any Python 3.9+:   python scripts/setup.py
Then: <venv python> scripts/reel.py key       (saves your ElevenLabs key)   and   <venv python> scripts/reel.py doctor"""
import subprocess, sys, venv
from pathlib import Path

root = Path(__file__).resolve().parent.parent
env = Path.home() / ".claude" / "venvs" / "explainer-reel"
py = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
if not py.exists():
    print("creating", env); venv.create(env, with_pip=True)
subprocess.check_call([str(py), "-m", "pip", "install", "-q", "-r", str(root / "requirements.txt")])
print(f"\nOK. Use this python for the skill:\n  {py}\nNext:\n  {py} {root / 'scripts' / 'reel.py'} key\n  {py} {root / 'scripts' / 'reel.py'} doctor")
