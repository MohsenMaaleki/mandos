"""CLI entrypoint (`mandos`) for installing, upgrading, and inspecting Mandos in any repository."""
import importlib.util
import json
import os
from pathlib import Path
import sys


def _kit_dir():
    here = Path(__file__).resolve().parent
    bundled = here / "_kit"
    if (bundled / ".factory" / "kit.json").is_file():
        return bundled
    repo_kit = here.parent / "kit"
    if (repo_kit / ".factory" / "kit.json").is_file():
        return repo_kit
    raise RuntimeError("Bundled Mandos kit not found")


def _load_factory(script_path):
    spec = importlib.util.spec_from_file_location("mandos_factory", str(script_path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    kit = _kit_dir()
    man = json.loads((kit / ".factory" / "kit.json").read_text(encoding="utf-8"))
    ver = man.get("version") or "?"
    if not args or args[0] in ("-h", "--help", "help"):
        print(
            f"mandos {ver} — deterministic gate & workflow kit for AI coding agents\n\n"
            "Quick commands (run inside your target git repository):\n"
            "  mandos init [--harness auto|claude|agy|gemini|codex|opencode|cursor|all] [--box-mode ship|strict|off]\n"
            "  mandos upgrade [--apply] [--tier gate|core|full]\n"
            "  mandos adapter [agy|gemini|codex|opencode|cursor] --write [--hooks]\n"
            "  mandos trust [--accept]\n"
            "  mandos doctor\n"
            "  mandos telemetry [--feature active | --last 7d]\n"
            "  mandos status | ready | next | carry | tidy [--apply]\n"
        )
        return 0
    if args[0] in ("-V", "--version", "version"):
        print(f"mandos {ver}")
        return 0
    os.environ.setdefault("MANDOS_KIT_DIR", str(kit))
    local_factory = Path.cwd() / "scripts" / "factory.py"
    use_bundled = args[0] in ("init", "upgrade", "manifest") or not local_factory.is_file()
    target = (kit / "scripts" / "factory.py") if use_bundled else local_factory
    mod = _load_factory(target)
    return mod.main(args)


if __name__ == "__main__":
    sys.exit(main())
