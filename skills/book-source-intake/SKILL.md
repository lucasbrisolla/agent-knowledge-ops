---
name: book-source-intake
description: Use quando um livro ou conjunto de documentos precisa entrar em um projeto de fonte como matéria-prima e biblioteca navegável, antes de destilação ou promoção.
---

# Book Source Intake

Use esta skill para executar o intake técnico de livros com o extrator do
`book-to-skill` e preservar a separação entre fonte bruta, biblioteca,
destilação e promoção.

## Quando Usar

- Há um livro, PDF, EPUB, DOCX, Markdown ou conjunto de documentos para
  alimentar um agente.
- O projeto de fonte já existe ou precisa ser criado.
- É necessário extrair texto, metadados e capítulos detectados antes da leitura
  seletiva.

## Pré-requisito

Crie um projeto de fonte para livros quando ele ainda não existir:

```bash
python3 tools/create-source-project.py caminho/do/projeto --template book
```

O extrator `book-to-skill` é um submódulo em `vendor/book-to-skill` e é usado
por padrão. Após clonar o repositório: `git submodule update --init`.
Para usar outro, passe `--extractor-root` ou defina `BOOK_TO_SKILL_ROOT`.

## Comando

```bash
python3 tools/extract-book-source.py \
  caminho/do/projeto \
  caminho/do/livro.epub
```

Ou, com extrator explícito:

```bash
python3 tools/extract-book-source.py \
  caminho/do/projeto \
  caminho/do/livro.pdf \
  --extractor-root vendor/book-to-skill \
  --mode technical
```

O modo `technical` é indicado para código, tabelas, fórmulas e diagramas. O
modo `text` é suficiente para prosa com pouca estrutura técnica e é o padrão.

## Saída

```text
projeto/
  raw/
    full_text.txt
    pdf_layout.txt      # só quando há um PDF com o mesmo nome ao lado do EPUB/DOCX
    metadata.json
  library/
    book-index.md       # mapa de capítulos com a linha de cada um
```

**Tabelas e gráficos.** Em EPUB, tabelas costumam ser imagem e **não entram em
`raw/full_text.txt`**. Quando existe um PDF vizinho, o intake o extrai com
`pdftotext -layout` para `raw/pdf_layout.txt`. Antes de afirmar que o livro não traz
um dado (por exemplo, "o livro não cita o Brasil"), busque também no PDF e por siglas
(uma coluna de país aparece como `BRA`, não como "Brasil"). O índice avisa quando não
há PDF vizinho ou quando as contagens de palavras divergem mais de 20%.

`metadata.json` preserva as métricas e fontes do extrator, com `output_text`
apontando para o arquivo persistido em `raw/`.

## Próxima Etapa

Depois do intake:

1. Abrir `library/book-index.md` (mapa de capítulos e linhas).
2. Confirmar a unidade de trabalho e o agente-alvo.
3. Aplicar `book-distillation` a um capítulo ou seção.
4. Registrar a decisão na matriz de promoção.
5. Usar `book-to-method-wiki` somente quando o destino já estiver definido.

## Guardrails

- Não criar `SKILL.md` automaticamente.
- Não promover `raw/` ou `library/` como conhecimento canônico.
- Não ler o livro inteiro sem unidade e destino editorial.
- Não sobrescrever artefatos sem `--overwrite` explícito.
- Não instalar dependências sem escolher `--install-missing ask|yes`.
- Não escrever diretamente em `method-wiki/`, `operations/` ou
  `agent-product/`.
- Não apagar `raw/`; ele mantém a rastreabilidade da fonte.
