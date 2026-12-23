#!/usr/bin/env python3
"""Lista os capítulos de um livro extraído e imprime um capítulo sem descrições de gráfico."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source_project.book_text import chapter_text, detect_chapters


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Lê raw/full_text.txt de um projeto de fonte. Sem número de capítulo, "
            "lista o mapa de capítulos; com número, imprime o capítulo."
        )
    )
    parser.add_argument("project", help="Pasta do projeto de fonte")
    parser.add_argument("chapter", nargs="?", type=int, help="Número do capítulo")
    parser.add_argument(
        "--source",
        default="raw/full_text.txt",
        help="Arquivo de texto dentro do projeto (padrão: raw/full_text.txt; use raw/pdf_layout.txt para tabelas)",
    )
    parser.add_argument(
        "--figures",
        action="store_true",
        help="Mantém as descrições de gráfico e diagrama",
    )
    args = parser.parse_args(argv)

    path = Path(args.project).expanduser() / args.source
    if not path.is_file():
        print(f"ERRO: arquivo não encontrado: {path}", file=sys.stderr)
        return 1
    text = path.read_text(encoding="utf-8", errors="replace")
    chapters = detect_chapters(text)
    if not chapters:
        print("ERRO: nenhum cabeçalho de capítulo detectado", file=sys.stderr)
        return 1

    if args.chapter is None:
        for chapter in chapters:
            print(f"{chapter.number:>3}  linhas {chapter.start}-{chapter.end}  {chapter.title}")
        return 0

    selected = next((chapter for chapter in chapters if chapter.number == args.chapter), None)
    if selected is None:
        numbers = ", ".join(str(chapter.number) for chapter in chapters)
        print(f"ERRO: capítulo {args.chapter} não encontrado (detectados: {numbers})", file=sys.stderr)
        return 1

    body = chapter_text(text, selected, keep_figures=args.figures)
    print(
        f"# Capítulo {selected.number}: {selected.title} "
        f"(linhas {selected.start}-{selected.end}, {len(body)} caracteres)",
        file=sys.stderr,
    )
    print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
