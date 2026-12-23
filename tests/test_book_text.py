from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from source_project.book_text import chapter_text, detect_chapters

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "tools" / "book-chapter.py"

BOOK = """Sumário
1 Primeiro
2 Segundo

PARTE I

CAPÍTULO 1
O PRIMEIRO
Texto do primeiro capítulo.
Gráfico de linhas com um eixo horizontal.
À esquerda, há um gráfico.
Mais texto do primeiro.

CAPÍTULO 2
O SEGUNDO COM UM TÍTULO LONGO QUE PASSA DE CENTO E VINTE CARACTERES PORQUE O LIVRO REAL TEM TÍTULOS ASSIM EM MAIÚSCULAS NO CABEÇALHO
Texto do segundo.

PARTE II

CAPÍTULO 3: Terceiro com título embutido
Texto do terceiro.

Notas
CAPÍTULO 1: O PRIMEIRO
CAPÍTULO 2: O SEGUNDO
"""


def test_detects_every_chapter_with_title_and_line_range() -> None:
    chapters = detect_chapters(BOOK)

    assert [chapter.number for chapter in chapters] == [1, 2, 3]
    assert chapters[0].title == "O PRIMEIRO"
    assert chapters[1].title.startswith("O SEGUNDO COM UM TÍTULO LONGO")
    assert chapters[2].title == "Terceiro com título embutido"
    assert chapters[0].start < chapters[0].end < chapters[1].start


def test_repeated_chapter_numbers_keep_the_occurrence_with_the_body() -> None:
    chapters = detect_chapters(BOOK)

    first = next(chapter for chapter in chapters if chapter.number == 1)
    assert "Texto do primeiro capítulo." in chapter_text(BOOK, first)


def test_chapter_text_drops_figure_descriptions_unless_asked() -> None:
    first = detect_chapters(BOOK)[0]

    filtered = chapter_text(BOOK, first)
    assert "Mais texto do primeiro." in filtered
    assert "Gráfico de linhas" not in filtered
    assert "À esquerda, há" not in filtered
    assert "Gráfico de linhas" in chapter_text(BOOK, first, keep_figures=True)


def test_book_chapter_cli_lists_and_prints(tmp_path: Path) -> None:
    project = tmp_path / "projeto"
    (project / "raw").mkdir(parents=True)
    (project / "raw" / "full_text.txt").write_text(BOOK, encoding="utf-8")

    listed = subprocess.run(
        [sys.executable, str(CLI), str(project)], text=True, capture_output=True, check=False
    )
    assert listed.returncode == 0, listed.stderr
    assert "O PRIMEIRO" in listed.stdout and "Terceiro com título embutido" in listed.stdout

    printed = subprocess.run(
        [sys.executable, str(CLI), str(project), "3"], text=True, capture_output=True, check=False
    )
    assert printed.returncode == 0, printed.stderr
    assert "Texto do terceiro." in printed.stdout

    missing = subprocess.run(
        [sys.executable, str(CLI), str(project), "9"], text=True, capture_output=True, check=False
    )
    assert missing.returncode == 1
    assert "detectados: 1, 2, 3" in missing.stderr
