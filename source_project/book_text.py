"""Mapa de capítulos e filtro de figuras sobre o texto extraído de um livro."""

from __future__ import annotations

import re
from dataclasses import dataclass

CHAPTER_HEADING = re.compile(
    r"^(?:CAP[ÍI]TULO|Cap[íi]tulo|CHAPTER|Chapter)\s+(\d+)\s*(?:[:.\-–—]\s*(.+))?$"
)
PART_HEADING = re.compile(r"^(?:PARTE|Parte|PART|Part)\s+[IVXLC\d]+\s*$")

# Descrições de gráficos e diagramas que o EPUB entrega como texto e que
# inflam a leitura sem trazer dado. As tabelas, quando são imagem, não
# aparecem aqui: ver `raw/pdf_layout.txt`.
FIGURE_PREFIXES = (
    "Gráfico de ",
    "Gráfico com ",
    "Diagrama com ",
    "Diagrama de ",
    "À esquerda, há",
    "À direita, há",
    "Sobre o gráfico",
)

MAX_TITLE_LENGTH = 120
MAX_UPPERCASE_TITLE_LENGTH = 220


@dataclass(frozen=True)
class Chapter:
    """Um capítulo detectado: número, título e intervalo de linhas (1-indexado)."""

    number: int
    title: str
    start: int
    end: int


def _find_headings(lines: list[str]) -> list[tuple[int, str, int | None, str]]:
    """Devolve (linha, tipo, número, título embutido) para capítulos e partes."""

    found: list[tuple[int, str, int | None, str]] = []
    for index, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        chapter = CHAPTER_HEADING.match(line)
        if chapter:
            found.append((index, "chapter", int(chapter.group(1)), (chapter.group(2) or "").strip()))
        elif PART_HEADING.match(line):
            found.append((index, "part", None, line))
    return found


def _next_title(lines: list[str], start: int) -> str:
    for line in lines[start : start + 4]:
        text = line.strip()
        if not text:
            continue
        limit = MAX_UPPERCASE_TITLE_LENGTH if text.isupper() else MAX_TITLE_LENGTH
        if len(text) <= limit and not CHAPTER_HEADING.match(text) and not PART_HEADING.match(text):
            return text
        break
    return ""


def detect_chapters(text: str) -> list[Chapter]:
    """Detecta capítulos pelo cabeçalho "CAPÍTULO N" e fecha cada um no próximo cabeçalho.

    Quando o mesmo número aparece mais de uma vez (sumário, notas finais), fica
    a ocorrência com o maior trecho de texto até o cabeçalho seguinte.
    """

    lines = text.splitlines()
    headings = _find_headings(lines)
    spans: list[Chapter] = []
    for position, (line_no, kind, number, inline_title) in enumerate(headings):
        if kind != "chapter" or number is None:
            continue
        end = headings[position + 1][0] - 1 if position + 1 < len(headings) else len(lines)
        title = inline_title or _next_title(lines, line_no)
        spans.append(Chapter(number=number, title=title, start=line_no, end=end))

    best: dict[int, Chapter] = {}
    for chapter in spans:
        current = best.get(chapter.number)
        if current is None or (chapter.end - chapter.start) > (current.end - current.start):
            best[chapter.number] = chapter
    return sorted(best.values(), key=lambda chapter: chapter.start)


def chapter_text(text: str, chapter: Chapter, *, keep_figures: bool = False) -> str:
    """Texto do capítulo, sem descrições de gráfico por padrão."""

    lines = text.splitlines()[chapter.start - 1 : chapter.end]
    if not keep_figures:
        lines = [line for line in lines if not line.strip().startswith(FIGURE_PREFIXES)]
    return "\n".join(line for line in lines if line.strip())
