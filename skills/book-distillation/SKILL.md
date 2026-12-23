---
name: book-distillation
description: Use when turning a book or long PDF into agent knowledge through chapter indexing, selective reading, and promotion decisions.
---

# Book Distillation

Use esta skill para destilação geral de livros.

Quando o destino for um `_method-wiki` existente, prefira a skill `book-to-method-wiki`, que é mais rigorosa e reduz risco de criar resumo sem operação.

## Fluxo

1. Criar ou abrir o índice do livro (`library/book-index.md` traz o mapa de capítulos).
2. Definir produto/agente alvo e lente de leitura.
3. Mapear capítulos para destinos provaveis.
4. Marcar status editorial por capítulo.
5. Escolher apenas um capítulo ou seção por sessao.
6. Destilar a unidade escolhida. Ler com `python3 tools/book-chapter.py projeto N` (remove descrições de gráfico); sem número, lista os capítulos. Tabelas: `--source raw/pdf_layout.txt`. Salvar a destilação de capítulo como `distillations/cap-NN-<slug>.md`; é essa convenção que alimenta a cobertura.
7. Decidir promoção.
8. Atualizar o índice para evitar releitura e rodar `python3 tools/sync-source-coverage.py projeto` (cobertura do manifesto derivada dos arquivos).

## Guardrails

- Não ler o livro inteiro sem unidade e destino.
- Não promover resumo de capítulo para method-wiki.
- Não criar novo MD se arquivo existente puder ser enriquecido.
- Permitir novo MD quando houver lacuna estrutural real.
- Para `_method-wiki`, definir arquivo alvo antes de ler o capítulo.

## Output

- índice atualizado
- nota de destilação
- decisão de promoção
- próximo capítulo prioritario
