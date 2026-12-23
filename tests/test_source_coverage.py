from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from source_project import validate_project
from source_project.coverage import promoted_ids, read_manifest_counts

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "tools" / "sync-source-coverage.py"
CHECK = ROOT / "tools" / "check-promotion-coverage.py"

MATRIX = """# Promotion Matrix

| ID | Achado |
|---|---|
| P-001 | a |

## Decisões

### Promover Agora

- P-001 a P-004 e P-007 (promovidos)
- P-009, P-010 e P-011 (para `x.md`)
- P-018 e P-019

### Aguardar Evidência

- P-005, P-006
"""

MANIFEST = """---
project: "livro"
source_type: "book"
source_name: "Livro"
source_url: ""
owner: ""
created: "2026-11-19"
status: "destilando"
target_agents: []
probable_outputs: []
---

# Source Manifest

## Cobertura

| Métrica | Valor |
|---|---:|
| Unidades destiladas | 1 |
| Itens promovidos | 5 |
"""


def _project(tmp_path: Path, chapters: int = 2) -> Path:
    project = tmp_path / "livro"
    for directory in ("raw", "library", "distillations", "promotions", "method-wiki", "operations", "agent-product"):
        (project / directory).mkdir(parents=True)
    (project / "raw" / "full_text.txt").write_text("x", encoding="utf-8")
    (project / "library" / "book-index.md").write_text("x", encoding="utf-8")
    (project / "README.md").write_text("# Livro\n", encoding="utf-8")
    (project / "source-manifest.md").write_text(MANIFEST, encoding="utf-8")
    (project / "promotion-matrix.md").write_text(MATRIX, encoding="utf-8")
    for number in range(1, chapters + 1):
        (project / "distillations" / f"cap-{number:02d}-x.md").write_text("x", encoding="utf-8")
    (project / "distillations" / "nota-transversal.md").write_text("x", encoding="utf-8")
    return project


def test_promoted_ids_expand_ranges_and_lists() -> None:
    assert promoted_ids(MATRIX) == [
        "P-001", "P-002", "P-003", "P-004", "P-007", "P-009", "P-010", "P-011", "P-018", "P-019",
    ]


def test_manifest_counts_are_read_from_the_coverage_table() -> None:
    assert read_manifest_counts(MANIFEST) == {"Unidades destiladas": 1, "Itens promovidos": 5}


def test_validator_warns_when_the_manifest_coverage_is_stale(tmp_path: Path) -> None:
    project = _project(tmp_path)

    report = validate_project(project)

    assert report.errors == ()
    joined = "\n".join(report.warnings)
    assert "Unidades destiladas = 1, mas os arquivos indicam 2" in joined
    assert "Itens promovidos = 5, mas os arquivos indicam 10" in joined


def test_sync_rewrites_the_numbers_and_the_warnings_disappear(tmp_path: Path) -> None:
    project = _project(tmp_path)

    run = subprocess.run([sys.executable, str(SYNC), str(project)], text=True, capture_output=True, check=False)

    assert run.returncode == 0, run.stderr
    assert "Unidades destiladas: 1 -> 2" in run.stdout
    counts = read_manifest_counts((project / "source-manifest.md").read_text(encoding="utf-8"))
    assert counts == {"Unidades destiladas": 2, "Itens promovidos": 10}
    assert not [w for w in validate_project(project).warnings if "cobertura" in w]

    check = subprocess.run([sys.executable, str(SYNC), str(project), "--check"], text=True, capture_output=True, check=False)
    assert check.returncode == 0


def _artifact(tmp_path: Path, declaration: str, body: str) -> Path:
    path = tmp_path / "mapa.html"
    path.write_text(f"<html><!-- {declaration} -->{body}</html>", encoding="utf-8")
    return path


def test_promotion_coverage_requires_a_decision_for_every_promoted_id(tmp_path: Path) -> None:
    project = _project(tmp_path)
    artifact = _artifact(
        tmp_path,
        "promotion-coverage: covers: P-001 P-002 ; excludes: P-003 P-004 P-007 P-009 P-010 P-011 P-018",
        '<div data-p="P-001"></div><div data-p="P-002"></div>',
    )

    run = subprocess.run([sys.executable, str(CHECK), str(project), str(artifact)], text=True, capture_output=True, check=False)

    assert run.returncode == 1
    assert "sem decisão" in run.stdout and "P-019" in run.stdout


def test_promotion_coverage_passes_when_covered_and_excluded_are_complete(tmp_path: Path) -> None:
    project = _project(tmp_path)
    artifact = _artifact(
        tmp_path,
        "promotion-coverage: covers: P-001 P-002 ; excludes: P-003 P-004 P-007 P-009 P-010 P-011 P-018 P-019",
        '<div data-p="P-001"></div><div data-p="P-002"></div>',
    )

    run = subprocess.run([sys.executable, str(CHECK), str(project), str(artifact)], text=True, capture_output=True, check=False)

    assert run.returncode == 0, run.stdout
    assert "cobre as promoções" in run.stdout


def test_promotion_coverage_flags_a_covered_id_missing_from_the_content(tmp_path: Path) -> None:
    project = _project(tmp_path)
    artifact = _artifact(
        tmp_path,
        "promotion-coverage: covers: P-001 P-002 ; excludes: P-003 P-004 P-007 P-009 P-010 P-011 P-018 P-019",
        '<div data-p="P-001"></div>',
    )

    run = subprocess.run([sys.executable, str(CHECK), str(project), str(artifact)], text=True, capture_output=True, check=False)

    assert run.returncode == 1
    assert "ausentes do conteúdo" in run.stdout and "P-002" in run.stdout


def test_promotion_coverage_accepts_several_ids_in_one_attribute(tmp_path: Path) -> None:
    project = _project(tmp_path)
    artifact = _artifact(
        tmp_path,
        "promotion-coverage: covers: P-001 P-002 ; excludes: P-003 P-004 P-007 P-009 P-010 P-011 P-018 P-019",
        '<div data-p="P-001 P-002"></div>',
    )

    run = subprocess.run([sys.executable, str(CHECK), str(project), str(artifact)], text=True, capture_output=True, check=False)

    assert run.returncode == 0, run.stdout
