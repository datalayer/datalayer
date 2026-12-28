# Copyright (c) 2023-2026 Datalayer, Inc.
# Distributed under the terms of the BSD 3-Clause License.

"""Raise every requirement in pyproject.toml to its latest public PyPI release.

Each requirement of [project].dependencies and of every
[project.optional-dependencies] list gets the floor ``>=<latest>``: a lower
bound it had (``>=``, ``==``, ``~=``, ``>``) is replaced, an upper bound
(``<5``) and extras and markers are kept. ``jupyterlab>=4.6.3,<5`` becomes
``jupyterlab>=<latest 4.x>,<5`` as long as the latest release is below the
upper bound; a latest release outside the kept bounds fails, so a major
release is a decision, not a silent pin.

Prints one line per package and exits non zero when PyPI cannot be read.

    python dev/pin_latest.py            # rewrite pyproject.toml
    python dev/pin_latest.py --check    # print what would change, write nothing
"""

from __future__ import annotations

import argparse
import json
import sys
import tomllib
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"
LOWER = {">=", "==", "~=", ">", "==="}


def latest(name: str) -> Version:
    """The latest non yanked, non pre-release version PyPI publishes."""
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/json", timeout=30) as response:
        data = json.load(response)
    versions = [
        Version(v)
        for v, files in data["releases"].items()
        if files and not all(f.get("yanked") for f in files) and not Version(v).is_prerelease
    ]
    if not versions:
        raise SystemExit(f"{name}: no public release on PyPI")
    return max(versions)


def raised(requirement: str, version: Version) -> str:
    req = Requirement(requirement)
    kept = [s for s in req.specifier if s.operator not in LOWER]
    specifier = SpecifierSet(",".join([f">={version}", *map(str, kept)]))
    if version not in SpecifierSet(",".join(map(str, kept))):
        raise SystemExit(f"{req.name}: latest {version} is outside {','.join(map(str, kept))}")
    extras = f"[{','.join(sorted(req.extras))}]" if req.extras else ""
    marker = f"; {req.marker}" if req.marker else ""
    ordered = ",".join(sorted((str(s) for s in specifier), key=lambda s: not s.startswith(">=")))
    return f"{req.name}{extras}{ordered}{marker}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="print the changes, write nothing")
    args = parser.parse_args()

    text = PYPROJECT.read_text()
    project = tomllib.loads(text)["project"]
    requirements = list(project.get("dependencies", []))
    for extra in project.get("optional-dependencies", {}).values():
        requirements.extend(extra)

    names = sorted({Requirement(r).name for r in requirements})
    with ThreadPoolExecutor(max_workers=16) as pool:
        versions = dict(zip(names, pool.map(latest, names)))

    changed = 0
    for requirement in requirements:
        new = raised(requirement, versions[Requirement(requirement).name])
        if new == requirement:
            print(f"  {requirement}")
            continue
        old, quoted = f'"{requirement}"', f'"{new}"'
        if text.count(old) != 1:
            raise SystemExit(f"{requirement}: found {text.count(old)} times in pyproject.toml")
        text = text.replace(old, quoted)
        changed += 1
        print(f"* {requirement} -> {new}")

    print(f"{changed} of {len(requirements)} requirements raised")
    if not args.check:
        PYPROJECT.write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
