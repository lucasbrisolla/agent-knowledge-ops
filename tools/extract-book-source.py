#!/usr/bin/env python3
"""Extrai livros para os artefatos de intake de um projeto de fonte."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from source_project import validate_project as validate_source_project
from source_project.book_text import detect_chapters

DEFAULT_EXTRACTOR_ROOT = ROOT / "vendor" / "book-to-skill"

# O extrator roda como processo externo. Filtre nomes associados a credenciais
# antes de repassar o ambiente; isso reduz exposição, mas não isola o processo.
SENSITIVE_ENV_MARKERS = (
    "API_KEY",
    "APIKEY",
    "ACCESS_KEY",
    "SECRET",
    "TOKEN",
    "PASSWORD",
    "PASSWD",
    "CREDENTIAL",
    "AUTH",
    "PRIVATE_KEY",
    "PRIVATEKEY",
    "DATABASE_URL",
    "DATABASE_DSN",
    "DB_URL",
    "DB_DSN",
    "REDIS_URL",
    "MONGO_URI",
    "MONGODB_URI",
    "POSTGRES_URL",
    "MYSQL_URL",
    "DSN",
    "CONNECTION_STRING",
    "AWS_",
    "AZURE_",
    "GOOGLE_",
    "GCP_",
    "CLOUDSDK_",
    "VERCEL_",
    "NETLIFY_",
    "GITHUB_",
    "GH_",
    "OPENAI_",
    "ANTHROPIC_",
    "GEMINI_",
    "SUPABASE_",
    "STRIPE_",
    "TWILIO_",
    "DOCKER_AUTH",
    "PIP_INDEX_URL",
    "PIP_EXTRA_INDEX_URL",
    "NPM_CONFIG_",
    "KUBECONFIG",
    "KUBE_CONFIG",
)


class IntakeError(RuntimeError):
    """Erro de configuração ou contrato do intake."""


class ExtractorError(RuntimeError):
    """Erro retornado pelo extrator externo."""

    def __init__(self, returncode: int) -> None:
        super().__init__(f"o extrator terminou com código {returncode}")
        self.returncode = returncode


@dataclass(frozen=True)
class ExtractorOutput:
    """Resultado normalizado que atravessa o seam do extrator externo."""

    text_path: Path
    metadata: dict[str, object]


PDF_LAYOUT_NAME = "pdf_layout.txt"
PDF_LAYOUT_TIMEOUT_SECONDS = 180
PDF_DIVERGENCE_LIMIT = 0.20


def find_pdf_companion(sources: list[str]) -> Path | None:
    """PDF vizinho (mesmo nome) de uma fonte que não é PDF, quando existir."""

    for source in sources:
        path = Path(source).expanduser()
        if path.suffix.lower() == ".pdf" or not path.is_file():
            continue
        companion = path.with_suffix(".pdf")
        if companion.is_file():
            return companion
    return None


def extract_pdf_layout(pdf: Path, destination: Path) -> str | None:
    """Extrai o PDF com `pdftotext -layout`. Devolve o motivo da falha, ou None."""

    tool = shutil.which("pdftotext")
    if tool is None:
        return "pdftotext não está instalado"
    try:
        result = subprocess.run(
            [tool, "-layout", str(pdf), str(destination)],
            capture_output=True,
            text=True,
            timeout=PDF_LAYOUT_TIMEOUT_SECONDS,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"pdftotext falhou: {exc}"
    if result.returncode or not destination.is_file():
        return f"pdftotext terminou com código {result.returncode}"
    return None


def word_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8", errors="replace").split())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Extrai um livro para raw/ e cria um índice em library/ "
            "sem promover o conteúdo para uma skill."
        )
    )
    parser.add_argument("project", help="Projeto de fonte já criado")
    parser.add_argument(
        "sources",
        nargs="+",
        help="Arquivo, pasta ou glob aceito pelo book-to-skill",
    )
    parser.add_argument(
        "--extractor-root",
        default="",
        help="Pasta do book-to-skill (padrão: vendor/book-to-skill; ou BOOK_TO_SKILL_ROOT)",
    )
    parser.add_argument(
        "--mode",
        choices=("technical", "text"),
        default="text",
        help="Modo de extração encaminhado ao book-to-skill",
    )
    parser.add_argument(
        "--install-missing",
        choices=("ask", "yes", "no"),
        default="no",
        help="Política de instalação de dependências do extrator",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Permite substituir os artefatos gerados anteriormente",
    )
    return parser


def resolve_extractor_script(explicit_root: str) -> Path:
    root_value = (
        explicit_root
        or os.environ.get("BOOK_TO_SKILL_ROOT", "")
        or str(DEFAULT_EXTRACTOR_ROOT)
    )

    root = Path(root_value).expanduser()
    script = root / "scripts" / "extract.py"
    if not script.is_file():
        raise IntakeError(f"extrator não encontrado em: {script}")
    return script.resolve()


def validate_project(project: Path) -> None:
    report = validate_source_project(project)
    if report.errors:
        raise IntakeError("projeto de fonte inválido: " + "; ".join(report.errors))


def artifact_paths(project: Path) -> tuple[Path, Path, Path]:
    return (
        project / "raw" / "full_text.txt",
        project / "raw" / "metadata.json",
        project / "library" / "book-index.md",
    )


def validate_output_state(project: Path, overwrite: bool) -> None:
    existing = [
        path
        for path in (*artifact_paths(project), project / "raw" / PDF_LAYOUT_NAME)
        if path.exists()
    ]
    if existing and not overwrite:
        names = ", ".join(str(path.relative_to(project)) for path in existing)
        raise IntakeError(
            f"artefatos já existem: {names}. Use --overwrite para substituir"
        )


def run_extractor(
    extractor_script: Path,
    sources: list[str],
    mode: str,
    install_missing: str,
    workdir: Path,
) -> None:
    command = [
        sys.executable,
        str(extractor_script),
        *sources,
        "--mode",
        mode,
        "--install-missing",
        install_missing,
    ]
    environment = {
        name: value
        for name, value in os.environ.items()
        if name != "BOOK_TO_SKILL_ROOT"
        and not any(marker in name.upper() for marker in SENSITIVE_ENV_MARKERS)
    }
    environment["BOOK_SKILL_WORKDIR"] = str(workdir)

    result = subprocess.run(
        command,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode:
        raise ExtractorError(result.returncode)


def load_extractor_output(workdir: Path) -> ExtractorOutput:
    text_path = workdir / "full_text.txt"
    metadata_path = workdir / "metadata.json"
    missing = [path.name for path in (text_path, metadata_path) if not path.is_file()]
    if missing:
        raise IntakeError(
            "o extrator terminou sem produzir: " + ", ".join(missing)
        )

    try:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IntakeError(f"metadata.json inválido: {exc}") from exc
    if not isinstance(metadata, dict):
        raise IntakeError("metadata.json deve conter um objeto JSON")
    return ExtractorOutput(text_path=text_path, metadata=metadata)


def as_text(value: object, fallback: str = "não informado") -> str:
    if value is None or value == "":
        return fallback
    return str(value)


def escape_table_cell(value: object) -> str:
    return as_text(value).replace("|", "\\|").replace("\n", " ")


def render_book_index(
    metadata: dict[str, object],
    sources: list[str],
    text: str = "",
    pdf_note: str = "",
) -> str:
    source_entries = metadata.get("sources")
    if not isinstance(source_entries, list):
        source_entries = []

    headings = metadata.get("chapter_headings_sample")
    if not isinstance(headings, list):
        headings = []

    lines = [
        "# Índice De Livro",
        "",
        "Índice de intake gerado a partir do `book-to-skill`.",
        "",
        "## Regra Editorial",
        "",
        "Esta pasta contém matéria-prima e navegação inicial. O conteúdo ainda",
        "não foi destilado nem promovido para `method-wiki/`, `operations/` ou",
        "`agent-product/`.",
        "",
        "## Intake",
        "",
        f"- Data: `{datetime.now(timezone.utc).astimezone().date().isoformat()}`",
        f"- Fonte(s) solicitada(s): {', '.join(f'`{source}`' for source in sources)}",
        f"- Formato detectado: `{escape_table_cell(metadata.get('format'))}`",
        f"- Método de extração: `{escape_table_cell(metadata.get('extraction_method'))}`",
        f"- Modo: `{escape_table_cell(metadata.get('extraction_mode'))}`",
        f"- Total de fontes: `{escape_table_cell(metadata.get('total_sources', len(source_entries)))}`",
        f"- Páginas: `{escape_table_cell(metadata.get('pages', 0))}`",
        f"- Palavras: `{escape_table_cell(metadata.get('words', 0))}`",
        f"- Tokens estimados: `{escape_table_cell(metadata.get('estimated_tokens', 0))}`",
        f"- Capítulos detectados: `{escape_table_cell(metadata.get('chapters_detected', 0))}`",
        f"- Sumário detectado: `{escape_table_cell('sim' if metadata.get('has_toc') else 'não')}`",
        "",
        "Artefatos: [texto extraído](../raw/full_text.txt) · [metadados](../raw/metadata.json)",
        "",
        "## Fontes Processadas",
        "",
        "| Arquivo | Formato | Método | Páginas | Capítulos | Sumário |",
        "|---|---|---|---:|---:|---|",
    ]

    if source_entries:
        for entry in source_entries:
            if not isinstance(entry, dict):
                continue
            lines.append(
                "| "
                + " | ".join(
                    (
                        escape_table_cell(entry.get("filename")),
                        escape_table_cell(entry.get("format")),
                        escape_table_cell(entry.get("extraction_method")),
                        escape_table_cell(entry.get("pages", 0)),
                        escape_table_cell(entry.get("chapters_detected", 0)),
                        escape_table_cell("sim" if entry.get("has_toc") else "não"),
                    )
                )
                + " |"
            )
    else:
        lines.append("| não informado | não informado | não informado | 0 | 0 | não |")

    chapters = detect_chapters(text) if text else []
    lines.extend(["", "## Mapa De Capítulos", ""])
    if chapters:
        lines.extend(
            [
                "Linhas de `raw/full_text.txt`. Para ler um capítulo sem descrições de gráfico:",
                "`python3 tools/book-chapter.py caminho/do/projeto N`.",
                "",
                "| Cap. | Título | Linhas |",
                "|---:|---|---|",
            ]
        )
        for chapter in chapters:
            lines.append(
                f"| {chapter.number} | {escape_table_cell(chapter.title or '(sem título)')} | {chapter.start}-{chapter.end} |"
            )
        detected = metadata.get("chapters_detected")
        if isinstance(detected, int) and detected != len(chapters):
            lines.extend(
                [
                    "",
                    f"Aviso: o extrator contou {detected} capítulos e este mapa tem {len(chapters)}. Conferir o texto.",
                ]
            )
    else:
        lines.append("Nenhum cabeçalho de capítulo (\"CAPÍTULO N\") foi detectado no texto.")

    lines.extend(["", "## Tabelas E Figuras", ""])
    lines.extend(pdf_note.splitlines() if pdf_note else [
        "Sem PDF vizinho. Em EPUB, tabelas e gráficos costumam ser imagem e **não aparecem em `raw/full_text.txt`**.",
        "Antes de afirmar que o livro não traz um dado, procurar a versão em PDF.",
    ])

    lines.extend(["", "## Capítulos Detectados (amostra do extrator)", ""])
    if headings:
        lines.extend(f"- {heading}" for heading in headings)
    else:
        lines.append("- Nenhum título de capítulo foi incluído nos metadados.")

    lines.extend(
        [
            "",
            "## Próxima Etapa",
            "",
            "Escolher uma unidade e aplicar `book-distillation` antes de qualquer",
            "promoção. Se o destino já for um `_method-wiki` existente, usar",
            "`book-to-method-wiki`.",
            "",
        ]
    )
    return "\n".join(lines)


def materialize(
    project: Path,
    sources: list[str],
    extractor_root: str,
    mode: str,
    install_missing: str,
    overwrite: bool,
) -> tuple[Path, Path, Path]:
    project = project.expanduser().resolve()
    validate_project(project)
    validate_output_state(project, overwrite)
    extractor_script = resolve_extractor_script(extractor_root)

    with tempfile.TemporaryDirectory(prefix="ako-book-intake-") as temporary:
        workdir = Path(temporary)
        run_extractor(extractor_script, sources, mode, install_missing, workdir)
        output = load_extractor_output(workdir)
        text_path, metadata_path, index_path = artifact_paths(project)

        with tempfile.TemporaryDirectory(prefix=".ako-book-intake-", dir=project) as staging:
            staging_path = Path(staging)
            staged_text = staging_path / "full_text.txt"
            staged_metadata = staging_path / "metadata.json"
            staged_index = staging_path / "book-index.md"

            shutil.copyfile(output.text_path, staged_text)
            metadata = dict(output.metadata)
            staged_layout = staging_path / PDF_LAYOUT_NAME
            pdf_note = ""
            companion = find_pdf_companion(sources)
            if companion is not None:
                failure = extract_pdf_layout(companion, staged_layout)
                if failure:
                    pdf_note = f"PDF vizinho encontrado ({companion.name}), mas a extração falhou: {failure}."
                    metadata["pdf_companion"] = {"path": str(companion), "error": failure}
                else:
                    main_words = int(metadata.get("words") or 0) or word_count(staged_text)
                    pdf_words = word_count(staged_layout)
                    metadata["pdf_companion"] = {
                        "path": str(companion),
                        "layout_text": str(project / "raw" / PDF_LAYOUT_NAME),
                        "words": pdf_words,
                    }
                    pdf_note = (
                        f"PDF vizinho extraído com layout para `raw/{PDF_LAYOUT_NAME}` "
                        f"({pdf_words} palavras; texto principal: {main_words}).\n"
                        "Em EPUB, tabelas e gráficos costumam ser imagem e não aparecem em `raw/full_text.txt`. "
                        f"Para dados tabulares, buscar siglas e rótulos em `raw/{PDF_LAYOUT_NAME}` "
                        "(por exemplo, a coluna de um país aparece como sigla, não como nome)."
                    )
                    if main_words and abs(pdf_words - main_words) / main_words > PDF_DIVERGENCE_LIMIT:
                        pdf_note += (
                            f"\n\nAviso: as contagens de palavras divergem mais de {int(PDF_DIVERGENCE_LIMIT * 100)}% "
                            "entre o texto principal e o PDF. Há conteúdo em só uma das versões."
                        )
            metadata["output_text"] = str(text_path)
            metadata["intake_tool"] = "book-to-skill"
            metadata["intake_date"] = datetime.now(timezone.utc).astimezone().date().isoformat()
            staged_metadata.write_text(
                json.dumps(metadata, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            staged_index.write_text(
                render_book_index(
                    metadata,
                    sources,
                    text=staged_text.read_text(encoding="utf-8", errors="replace"),
                    pdf_note=pdf_note,
                ),
                encoding="utf-8",
            )
            to_install = {
                text_path: staged_text,
                metadata_path: staged_metadata,
                index_path: staged_index,
            }
            if staged_layout.is_file():
                to_install[project / "raw" / PDF_LAYOUT_NAME] = staged_layout
            commit_artifacts(to_install, staging_path, overwrite)

    return text_path, metadata_path, index_path


def commit_artifacts(
    staged: dict[Path, Path],
    staging_path: Path,
    overwrite: bool,
) -> None:
    """Instala o conjunto de artefatos e restaura o estado em caso de falha."""

    backups: dict[Path, Path] = {}
    installed: list[Path] = []
    try:
        for destination in staged:
            if destination.exists():
                if not overwrite:
                    raise IntakeError(
                        f"artefatos já existem: {destination.name}. Use --overwrite para substituir"
                    )
                backup = staging_path / f"backup-{len(backups)}-{destination.name}"
                shutil.copy2(destination, backup)
                backups[destination] = backup

        for destination, source in staged.items():
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            installed.append(destination)
    except OSError as exc:
        for destination in installed:
            backup = backups.get(destination)
            if backup and backup.is_file():
                shutil.copyfile(backup, destination)
            else:
                destination.unlink(missing_ok=True)
        raise IntakeError(f"não foi possível materializar o intake: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        text_path, metadata_path, index_path = materialize(
            project=Path(args.project),
            sources=args.sources,
            extractor_root=args.extractor_root,
            mode=args.mode,
            install_missing=args.install_missing,
            overwrite=args.overwrite,
        )
    except ExtractorError as exc:
        return exc.returncode
    except IntakeError as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 1

    print("Intake de livro concluído.")
    print(f"Texto: {text_path}")
    print(f"Metadados: {metadata_path}")
    print(f"Índice: {index_path}")
    print("Próxima etapa: escolher uma unidade e aplicar book-distillation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
