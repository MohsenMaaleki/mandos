#!/usr/bin/env python3
"""Zero-dependency 1-line bootstrap installer for Mandos.

Usage (inside your target git repository):
  macOS / Linux / Git Bash:
    curl -fsSL https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python3 -
    curl -fsSL https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python3 - --harness gemini
  Windows PowerShell:
    irm https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python -
    $env:MANDOS_HARNESS="agy"; irm https://raw.githubusercontent.com/MohsenMaaleki/mandos/main/install.py | python -
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

DEFAULT_REPO = "https://github.com/MohsenMaaleki/mandos.git"


def main(argv=None):
    if sys.version_info < (3, 9):
        print("INIT=ERROR Python 3.9 or newer is required", file=sys.stderr)
        return 3
    args = list(sys.argv[1:] if argv is None else argv)
    if args[:1] == ["--"]:
        args = args[1:]
    env_h = os.environ.get("MANDOS_HARNESS", "").strip()
    if env_h and "--harness" not in args:
        args = ["--harness", env_h, *args]
    env_bm = os.environ.get("MANDOS_BOX_MODE", "").strip()
    if env_bm and "--box-mode" not in args:
        args = ["--box-mode", env_bm, *args]
    here = Path(__file__).resolve().parent if "__file__" in globals() else None
    if here and (here / "kit" / "scripts" / "factory.py").is_file() and (here / "kit" / ".factory" / "kit.json").is_file():
        return subprocess.call([sys.executable, "-I", "-B", str(here / "kit" / "scripts" / "factory.py"), "init", *args])
    repo = os.environ.get("MANDOS_REPO_URL", DEFAULT_REPO).strip() or DEFAULT_REPO
    ref = os.environ.get("MANDOS_REF", "").strip()
    with tempfile.TemporaryDirectory(prefix="mandos-install-") as td:
        cmd = ["git", "clone", "--depth", "1", "--quiet"]
        if ref:
            cmd += ["--branch", ref]
        cmd += [repo, td]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            print(f"INIT=ERROR could not clone {repo}: {r.stderr.strip() or 'git clone failed'}", file=sys.stderr)
            return 3
        fpy = Path(td) / "kit" / "scripts" / "factory.py"
        if not fpy.is_file():
            print(f"INIT=ERROR {repo} does not contain kit/scripts/factory.py", file=sys.stderr)
            return 3
        env = dict(os.environ, MANDOS_KIT_DIR=str(Path(td) / "kit"))
        return subprocess.call([sys.executable, "-I", "-B", str(fpy), "init", *args], env=env)


if __name__ == "__main__":
    sys.exit(main())
