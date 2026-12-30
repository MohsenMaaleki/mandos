"""Zero-dependency PEP 517 build backend that bundles `mandos_cli` and `kit/` (including dotfiles) into a wheel."""
import base64
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent


def _version():
    man = json.loads((ROOT / "kit" / ".factory" / "kit.json").read_text(encoding="utf-8"))
    return str(man.get("version") or "0.3.6")


def _kit_rel_paths():
    man = json.loads((ROOT / "kit" / ".factory" / "kit.json").read_text(encoding="utf-8"))
    rels = sorted(set((man.get("files") or {}).keys()) | {".factory/kit.json", "INSTALL.md"})
    return [r for r in rels if (ROOT / "kit" / r).is_file()]


def get_requires_for_build_wheel(config_settings=None):
    return []


def get_requires_for_build_sdist(config_settings=None):
    return []


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    ver = _version()
    dist = f"mandos-{ver}"
    whl_name = f"{dist}-py3-none-any.whl"
    whl_path = Path(wheel_directory) / whl_name
    records = []

    def add_bytes(zf, arcname, data, exec_bit=False):
        zi = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = (0o100755 if exec_bit else 0o100644) << 16
        zf.writestr(zi, data)
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
        records.append(f"{arcname},sha256={digest},{len(data)}")

    with zipfile.ZipFile(whl_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        add_bytes(zf, "mandos_cli/__init__.py", (ROOT / "mandos_cli" / "__init__.py").read_bytes())
        for rel in _kit_rel_paths():
            raw = (ROOT / "kit" / rel).read_bytes()
            is_exec = rel.endswith(".sh") or (rel.startswith(".githooks/") and not rel.endswith(".gitattributes"))
            add_bytes(zf, f"mandos_cli/_kit/{rel}", raw, exec_bit=is_exec)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        metadata = (
            "Metadata-Version: 2.1\n"
            "Name: mandos\n"
            f"Version: {ver}\n"
            "Summary: Deterministic gate and multi-agent SDLC kit for AI coding agents.\n"
            "Home-page: https://github.com/MohsenMaaleki/mandos\n"
            "License: MIT\n"
            "Requires-Python: >=3.9\n"
            "Description-Content-Type: text/markdown\n\n"
            + readme
        ).encode("utf-8")
        wheel_meta = (
            "Wheel-Version: 1.0\n"
            "Generator: mandos-pep517\n"
            "Root-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        ).encode("utf-8")
        entry_pts = b"[console_scripts]\nmandos = mandos_cli:main\n"
        info_dir = f"{dist}.dist-info"
        add_bytes(zf, f"{info_dir}/METADATA", metadata)
        add_bytes(zf, f"{info_dir}/WHEEL", wheel_meta)
        add_bytes(zf, f"{info_dir}/entry_points.txt", entry_pts)
        if (ROOT / "LICENSE").is_file():
            add_bytes(zf, f"{info_dir}/LICENSE", (ROOT / "LICENSE").read_bytes())
        rec_arc = f"{info_dir}/RECORD"
        records.append(f"{rec_arc},,")
        zi = zipfile.ZipInfo(rec_arc, date_time=(2026, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o100644 << 16
        zf.writestr(zi, ("\n".join(records) + "\n").encode("utf-8"))
    return whl_name


def build_sdist(sdist_directory, config_settings=None):
    ver = _version()
    dist = f"mandos-{ver}"
    tar_name = f"{dist}.tar.gz"
    tar_path = Path(sdist_directory) / tar_name
    top_files = ["pyproject.toml", "_build_backend.py", "install.py", "README.md", "LICENSE", "mandos_cli/__init__.py"]
    with tarfile.open(tar_path, "w:gz") as tf:
        for rel in top_files:
            p = ROOT / rel
            if p.is_file():
                tf.add(p, arcname=f"{dist}/{rel}")
        for rel in _kit_rel_paths():
            tf.add(ROOT / "kit" / rel, arcname=f"{dist}/kit/{rel}")
    return tar_name
