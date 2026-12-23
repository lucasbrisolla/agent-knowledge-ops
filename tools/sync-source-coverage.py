#!/usr/bin/env python3
"""Recalcula a tabela de cobertura do manifesto a partir dos arquivos do projeto."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source_project.coverage import coverage_warnings, sync_manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Atualiza 'Unidades destiladas' (arquivos distillations/cap-*.md) e 'Itens promovidos' "
            "(IDs em '### Promover Agora' da matriz) em source-manifest.md."
        )
    )
    parser.add_argument("project", help="Pasta do projeto de fonte")
    parser.add_argument("--check", action="store_true", help="Só confere; sai com 1 se houver divergência")
    args = parser.parse_args(argv)

    project = Path(args.project).expanduser()
    if not (project / "source-manifest.md").is_file():
        print(f"ERRO: source-manifest.md não encontrado em {project}", file=sys.stderr)
        return 1

    if args.check:
        warnings = coverage_warnings(project)
        for warning in warnings:
            print(f"DIVERGE: {warning}")
        if not warnings:
            print("Cobertura em dia.")
        return 1 if warnings else 0

    changed = sync_manifest(project)
    if not changed:
        print("Cobertura em dia.")
        return 0
    for label, (before, after) in changed.items():
        print(f"{label}: {before} -> {after}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
