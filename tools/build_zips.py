#!/usr/bin/env python3
"""Build dist/<skill>.zip for every skill (skill folder at the zip root, as Claude's upload expects)."""
import os
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "sync.py")], check=True)
    dist = os.path.join(ROOT, "dist")
    os.makedirs(dist, exist_ok=True)
    skills_root = os.path.join(ROOT, "skills")
    for sport in sorted(os.listdir(skills_root)):
        sdir = os.path.join(skills_root, sport)
        if not os.path.isdir(sdir):
            continue
        for name in sorted(os.listdir(sdir)):
            src = os.path.join(sdir, name)
            if not os.path.isfile(os.path.join(src, "SKILL.md")):
                continue
            out = os.path.join(dist, f"{name}.zip")
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                for base, dirs, files in os.walk(src):
                    dirs[:] = [d for d in dirs if d != "__pycache__"]
                    for f in files:
                        if not f.endswith(".pyc"):
                            p = os.path.join(base, f)
                            z.write(p, os.path.join(name, os.path.relpath(p, src)))
            print("built", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main()
