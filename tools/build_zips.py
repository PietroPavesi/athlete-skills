#!/usr/bin/env python3
"""Build dist/<skill>.zip for every skill (skill folder at the zip root, as Claude's upload expects),
plus dist/<sport>-skills.zip per sport and dist/athlete-skills-all.zip with every skill zip."""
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
    all_names = []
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
        # one download with every skill zip of this sport, for uploading in the Claude apps
        bundle = os.path.join(dist, f"{sport}-skills.zip")
        names = [n for n in sorted(os.listdir(sdir)) if os.path.isfile(os.path.join(sdir, n, "SKILL.md"))]
        with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as z:
            for n in names:
                z.write(os.path.join(dist, f"{n}.zip"), f"{sport}-skills/{n}.zip")
        print("built", os.path.relpath(bundle, ROOT))
        all_names.extend((sport, n) for n in names)
    # one download with every skill zip of every sport
    full = os.path.join(dist, "athlete-skills-all.zip")
    with zipfile.ZipFile(full, "w", zipfile.ZIP_DEFLATED) as z:
        for sport, n in all_names:
            z.write(os.path.join(dist, f"{n}.zip"), f"athlete-skills/{sport}/{n}.zip")
    print("built", os.path.relpath(full, ROOT))


if __name__ == "__main__":
    main()
