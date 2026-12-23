"""Cobertura derivada de um projeto de fonte: números que não devem ser escritos à mão."""

from __future__ import annotations

import re
from pathlib import Path

ID_PATTERN = re.compile(r"\bP-(\d+)\b")
RANGE_PATTERN = re.compile(r"\bP-(\d+)\s+(?:a|até|–|-)\s+P-(\d+)\b")
PROMOTE_HEADING = "### Promover Agora"
DISTILLED_ROW = "Unidades destiladas"
PROMOTED_ROW = "Itens promovidos"


def promoted_ids(matrix_text: str) -> list[str]:
    """IDs listados em "### Promover Agora" da matriz, com faixas ("P-001 a P-004") expandidas."""

    lines = matrix_text.splitlines()
    try:
        start = next(i for i, line in enumerate(lines) if line.strip() == PROMOTE_HEADING)
    except StopIteration:
        return []
    block: list[str] = []
    for line in lines[start + 1 :]:
        if line.startswith("#"):
            break
        block.append(line)
    text = "\n".join(block)

    numbers: set[int] = set()
    for low, high in RANGE_PATTERN.findall(text):
        numbers.update(range(int(low), int(high) + 1))
    text_without_ranges = RANGE_PATTERN.sub(" ", text)
    numbers.update(int(number) for number in ID_PATTERN.findall(text_without_ranges))
    return [f"P-{number:03d}" for number in sorted(numbers)]


def distilled_chapter_units(project: Path) -> int:
    """Capítulos destilados: arquivos `cap-*.md` em distillations/ (notas transversais ficam fora)."""

    directory = project / "distillations"
    if not directory.is_dir():
        return 0
    return len(list(directory.glob("cap-*.md")))


def read_manifest_counts(manifest_text: str) -> dict[str, int]:
    """Lê os números da tabela de cobertura do manifesto."""

    counts: dict[str, int] = {}
    for label in (DISTILLED_ROW, PROMOTED_ROW):
        match = re.search(rf"^\|\s*{label}\s*\|\s*(\d+)\s*\|", manifest_text, flags=re.MULTILINE)
        if match:
            counts[label] = int(match.group(1))
    return counts


def derived_counts(project: Path) -> dict[str, int]:
    matrix = project / "promotion-matrix.md"
    promoted = promoted_ids(matrix.read_text(encoding="utf-8")) if matrix.is_file() else []
    return {
        DISTILLED_ROW: distilled_chapter_units(project),
        PROMOTED_ROW: len(promoted),
    }


def coverage_warnings(project: Path) -> list[str]:
    """Avisos quando a tabela de cobertura do manifesto diverge do que os arquivos mostram."""

    manifest = project / "source-manifest.md"
    if not manifest.is_file():
        return []
    written = read_manifest_counts(manifest.read_text(encoding="utf-8"))
    if not written:
        return []
    derived = derived_counts(project)
    warnings: list[str] = []
    for label, value in written.items():
        if label == DISTILLED_ROW and derived[label] == 0:
            continue  # projeto sem convenção cap-*.md: não há o que comparar
        if value != derived[label]:
            warnings.append(
                f"cobertura desatualizada em source-manifest.md: {label} = {value}, "
                f"mas os arquivos indicam {derived[label]} "
                "(rode tools/sync-source-coverage.py)"
            )
    return warnings


def sync_manifest(project: Path) -> dict[str, tuple[int, int]]:
    """Reescreve os números da cobertura. Devolve {rótulo: (antes, depois)} do que mudou."""

    manifest = project / "source-manifest.md"
    text = manifest.read_text(encoding="utf-8")
    written = read_manifest_counts(text)
    derived = derived_counts(project)
    changed: dict[str, tuple[int, int]] = {}
    for label, before in written.items():
        if label == DISTILLED_ROW and derived[label] == 0:
            continue
        after = derived[label]
        if before != after:
            text = re.sub(
                rf"^(\|\s*{label}\s*\|\s*)\d+(\s*\|)",
                rf"\g<1>{after}\g<2>",
                text,
                count=1,
                flags=re.MULTILINE,
            )
            changed[label] = (before, after)
    if changed:
        manifest.write_text(text, encoding="utf-8")
    return changed
