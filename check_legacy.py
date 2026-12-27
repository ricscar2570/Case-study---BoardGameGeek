"""Verify original Git blobs including LFS pointers without LFS downloads."""
import json
import subprocess
from pathlib import Path

expected = json.loads(Path("evidence/legacy.json").read_text())
for path, digest in expected.items():
    actual = subprocess.check_output(["git", "rev-parse", "HEAD:" + path], text=True).strip()
    if digest != actual:
        raise SystemExit(f"Legacy blob changed: {path}")
print(len(expected), "original Git blobs intact")
