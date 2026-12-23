#!/usr/bin/env python3
"""Confere se um artefato derivado cobre os itens promovidos de um projeto de fonte.

O artefato (HTML, nota, painel) declara, num comentário, quais IDs da matriz ele
cobre e quais deixa de fora de propósito:

    <!-- promotion-coverage: covers: P-001 P-002 ; excludes: P-003 P-004 -->

Cada ID coberto precisa aparecer no arquivo em um atributo `data-p="P-001 P-002"`
(HTML; vários IDs separados por espaço) ou como o próprio ID (Markdown). Falha quando um item promovido não está em nenhum dos dois
grupos, o que acontece sempre que uma promoção nova chega e o artefato não foi
revisado.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source_project.coverage import promoted_ids

DECLARATION = re.compile(
    r"promotion-coverage:\s*covers:(?P<covers>[^;]*);\s*excludes:(?P<excludes>.*?)-->",
    flags=re.DOTALL,
)
ID = re.compile(r"P-\d+")
DATA_ATTRIBUTE = re.compile(r'data-p="([^"]*)"')


def check(project: Path, artifact: Path) -> list[str]:
    matrix = (project / "promotion-matrix.md").read_text(encoding="utf-8")
    promoted = set(promoted_ids(matrix))
    text = artifact.read_text(encoding="utf-8")
    declaration = DECLARATION.search(text)
    if declaration is None:
        return [f"{artifact.name} não declara 'promotion-coverage: covers: ... ; excludes: ...'"]

    covers = set(ID.findall(declaration.group("covers")))
    excludes = set(ID.findall(declaration.group("excludes")))
    problems: list[str] = []

    undecided = sorted(promoted - covers - excludes)
    if undecided:
        problems.append("promovidos sem decisão no artefato (cobrir ou excluir): " + ", ".join(undecided))

    unknown = sorted((covers | excludes) - promoted)
    if unknown:
        problems.append("IDs declarados que não estão em 'Promover Agora': " + ", ".join(unknown))

    tagged = {
        item
        for attribute in DATA_ATTRIBUTE.findall(text)
        for item in attribute.split()
    }
    absent = sorted(
        item for item in covers if item not in tagged and not _mentioned_outside_declaration(text, item, declaration)
    )
    if absent:
        problems.append("IDs declarados como cobertos, mas ausentes do conteúdo: " + ", ".join(absent))
    return problems


def _mentioned_outside_declaration(text: str, item: str, declaration: re.Match[str]) -> bool:
    outside = text[: declaration.start()] + text[declaration.end() :]
    return re.search(rf"\b{re.escape(item)}\b", outside) is not None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Confere a cobertura de promoções num artefato derivado.")
    parser.add_argument("project", help="Pasta do projeto de fonte")
    parser.add_argument("artifact", help="Arquivo derivado (HTML ou Markdown)")
    args = parser.parse_args(argv)

    project = Path(args.project).expanduser()
    artifact = Path(args.artifact).expanduser()
    for path in (project / "promotion-matrix.md", artifact):
        if not path.is_file():
            print(f"ERRO: arquivo não encontrado: {path}", file=sys.stderr)
            return 1

    problems = check(project, artifact)
    for problem in problems:
        print(f"DIVERGE: {problem}")
    if problems:
        return 1
    print(f"{artifact.name} cobre as promoções de {project.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
