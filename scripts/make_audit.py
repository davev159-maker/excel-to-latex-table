"""Build and serialise the `<table>.audit.json` sidecar.

Public API:

    build_audit(tex_file, source_path, table_type, default_transforms, cells, structural)
    write_audit(tex_file, audit_dict) -> path

`cells` is a list of dicts with required keys:
    {row_label, col_label, source_value, transform, output_value}

The writer atomically replaces any pre-existing audit file (temp + rename).
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0"
GENERATOR_TAG = "excel-to-latex-table v1.0.0"


def _sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def audit_path_for(tex_file: str | Path) -> Path:
    tex = Path(tex_file)
    return tex.with_suffix(".audit.json")


def build_audit(
    tex_file: str | Path,
    source_path: str | Path | None,
    table_type: str,
    default_transforms: dict[str, str],
    cells: list[dict[str, Any]],
    structural: dict[str, Any] | None = None,
    mode: str = "convert",
) -> dict[str, Any]:
    tex = Path(tex_file)
    src = Path(source_path) if source_path else None
    source_block = None
    if src is not None and src.exists():
        source_block = {
            "type": src.suffix.lstrip(".").lower() or "unknown",
            "path": str(src),
            "sha256": _sha256(src),
        }
    elif src is not None:
        source_block = {
            "type": src.suffix.lstrip(".").lower() or "unknown",
            "path": str(src),
            "sha256": None,
        }
    return {
        "schema_version": SCHEMA_VERSION,
        "tex_file": tex.name,
        "source": source_block,
        "table_type": table_type,
        "generated_at": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generated_by": f"{GENERATOR_TAG} ({mode} mode)",
        "default_transforms": default_transforms,
        "cells": cells,
        "structural": structural or {},
    }


def write_audit(tex_file: str | Path, audit: dict[str, Any]) -> Path:
    target = audit_path_for(tex_file)
    tmp = target.with_suffix(".audit.tmp.json")
    tmp.write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, target)
    return target


def read_audit(tex_file: str | Path) -> dict[str, Any] | None:
    p = audit_path_for(tex_file)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Dump an existing .audit.json")
    ap.add_argument("tex_file")
    args = ap.parse_args()
    a = read_audit(args.tex_file)
    if a is None:
        print(f"No audit found for {args.tex_file}")
        raise SystemExit(1)
    print(json.dumps(a, indent=2, ensure_ascii=False))
