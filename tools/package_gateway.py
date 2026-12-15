"""Build the Python 3.11 Linux Lambda ZIP with the same pinned recipe linter as the app."""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def build(destination: Path) -> None:
    with TemporaryDirectory() as staging:
        target = Path(staging)
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--disable-pip-version-check",
                "--no-cache-dir",
                "--only-binary=:all:",
                "--implementation",
                "cp",
                "--python-version",
                "3.11",
                "--platform",
                "manylinux2014_x86_64",
                "--platform",
                "manylinux_2_17_x86_64",
                "--no-compile",
                "--target",
                staging,
                "-r",
                str(ROOT / "services/gateway/requirements.txt"),
            ],
            check=True,
        )
        for src, dest in (
            ("packages/mcp", "packages/mcp"),
            ("services/gateway", "services/gateway"),
            ("services/physics", "services/physics"),
            ("packages/core/gastrophysics", "packages/core/gastrophysics"),
            ("platforms/librekitchen/app", "app"),
            ("platforms/librekitchen/openfood_schemas", "openfood_schemas"),
        ):
            shutil.copytree(
                ROOT / src, target / dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
            )
        shutil.copyfile(
            ROOT / "apps/web/public/specifications/stack2/schemas/kff/dag.v1.1.json",
            target / "services/gateway/contracts/dag.v1.1.json",
        )
        (target / "services/__init__.py").touch()
        with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED) as archive:
            for p in sorted(target.rglob("*")):
                if p.is_file():
                    entry = zipfile.ZipInfo(
                        p.relative_to(target).as_posix(), (2026, 12, 13, 0, 0, 0)
                    )
                    entry.external_attr = 0o100644 << 16
                    archive.writestr(entry, p.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
