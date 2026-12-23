<p align="center">
  <img src="assets/knowledge-refinery.svg" alt="Diagrama do fluxo de refinaria de conhecimento" width="760">
</p>

<h1 align="center">Agent Knowledge Ops</h1>

<p align="center">
  Transforme fontes brutas em conhecimento rastreável, métodos reutilizáveis e capacidades operacionais para agentes.
</p>

<p align="center">
  <a href="#visão-geral">Visão geral</a> ·
  <a href="#fluxo-de-trabalho">Fluxo de trabalho</a> ·
  <a href="#comece-pela-tarefa">Comece pela tarefa</a> ·
  <a href="#projeto-de-fonte">Projeto de fonte</a> ·
  <a href="#estrutura-do-repositório">Estrutura</a>
</p>

## Visão geral

O `agent-knowledge-ops` é uma refinaria operacional de conhecimento para agentes. Ele organiza a passagem de fontes brutas para conhecimento promovido, método, operações e produtos de agente.

A ideia central é simples: um agente não precisa apenas de mais contexto. Ele precisa de conhecimento selecionado com critério, rastreável até a fonte e ligado a uma forma de uso.

```text
source intake
-> library
-> distillation
-> promotion decision
-> knowledge / method / operation
-> agent product, se houver maturidade
```

## O que o produto resolve

| Capacidade | O que você consegue fazer |
| --- | --- |
| Captura rastreável | Organizar livros, vídeos, artigos, posts, sites, PDFs e transcrições sem perder a fonte original. |
| Biblioteca navegável | Dividir fontes grandes ou recorrentes em unidades discretas de trabalho. |
| Destilação | Extrair ideias, evidências, lacunas e decisões por capítulo, vídeo, artigo, thread ou trimestre. |
| Síntese | Comparar evidências de múltiplas fontes antes de promover conhecimento. |
| Promoção | Decidir se algo deve virar conhecimento canônico, method-wiki, skill, workflow ou template. |
| Agente-produto | Criar e validar um scaffold somente quando já existe desenho, fronteira e uso suficientes. |

## Para quem é

Use o kit quando você precisa:

- transformar uma fonte grande em conhecimento reutilizável;
- manter rastreabilidade entre fonte, destilação e decisão editorial;
- promover conhecimento para um method-wiki, uma skill, um workflow ou um template;
- decidir se um caso recorrente realmente precisa de um agente-produto;
- preservar a diferença entre matéria-prima, método e operação.

## Fluxo de trabalho

Use a menor forma operacional suficiente para o problema atual:

1. Escolha a fonte e uma unidade pequena de trabalho: capítulo, vídeo, artigo, thread, seção ou trimestre.
2. Crie uma biblioteca quando a fonte for grande ou recorrente.
3. Destile cada unidade com uma pergunta editorial clara.
4. Registre o que deve ser promovido, o que já está coberto e o que deve aguardar.
5. Promova apenas conhecimento com destino e uso definidos.
6. Crie uma operação ou um agente-produto somente quando houver método, fronteira e caso de uso recorrente.

O fluxo completo está descrito no [`FRAMEWORK.md`](FRAMEWORK.md). A separação entre camadas está em [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Comece pela tarefa

Escolha o ponto de entrada que corresponde ao trabalho:

| Tarefa | Ponto de entrada |
| --- | --- |
| Criar um projeto de fonte | [`source-project-setup`](skills/source-project-setup/SKILL.md) |
| Validar um projeto de fonte | `python3 tools/validate-source-project.py caminho/do/projeto` |
| Criar uma biblioteca de canal ou playlist | [`youtube-channel-intake`](skills/youtube-channel-intake/SKILL.md) |
| Destilar livros ou vídeos | [`book-distillation`](skills/book-distillation/SKILL.md) ou [`youtube-distillation`](skills/youtube-distillation/SKILL.md) |
| Sintetizar evidências de múltiplas fontes | [`knowledge-synthesis-framework`](frameworks/knowledge-synthesis-framework.md) e [`evidence-bundle`](templates/evidence-bundle.md) |
| Pesquisar uma empresa antes da destilação | [`company-web-research`](skills/company-web-research/SKILL.md) |
| Decidir se algo deve ser promovido | [`promotion-decision`](skills/promotion-decision/SKILL.md) |
| Criar um agente-produto candidato | [`agent-product-creation`](skills/agent-product-creation/SKILL.md) ou [`agent-product-scaffold`](skills/agent-product-scaffold/SKILL.md) |
| Revisar a arquitetura de um agente existente | [`reviewing-agent-architecture`](skills/reviewing-agent-architecture/SKILL.md) |

Para síntese, consulte também o contrato de [`evidence-bundle`](schemas/evidence-bundle.schema.md). Para priorizar fontes por tipo de pergunta, use o [`source-priority-framework`](frameworks/source-priority-framework.md).

## Projeto de fonte

Antes de destilar uma fonte grande, crie um projeto de fonte:

```text
project/
  README.md
  source-manifest.md
  promotion-matrix.md
  raw/
  library/
  distillations/
  promotions/
  method-wiki/
  operations/
  agent-product/
```

Cada camada tem uma função:

- `raw/`: preserva a matéria-prima original ou exportada;
- `library/`: cria um índice navegável e unidades discretas;
- `distillations/`: registra a leitura refinada por unidade;
- `promotions/`: documenta decisões editoriais e justificativas;
- `method-wiki/`: recebe conhecimento promovido como método;
- `operations/`: recebe skills, workflows, playbooks e templates candidatos;
- `agent-product/`: fica reservado para um produto quando houver maturidade suficiente.

### Tipos de fonte

Os templates de projeto cobrem:

- `youtube`: canal ou playlist, com `vídeo` como unidade principal;
- `book`: livro, com `capítulo` como unidade principal;
- `earnings-calls`: resultados de empresas abertas, com `empresa + trimestre` como unidade principal.

Para uma coleção de livros no padrão `books/<tema>/`, use [`book-collection-setup`](skills/book-collection-setup/SKILL.md). Para extrair um livro para `raw/` e criar `library/book-index.md`, use [`book-source-intake`](skills/book-source-intake/SKILL.md). Quando um livro deve alimentar um `_method-wiki` existente, use [`book-to-method-wiki`](skills/book-to-method-wiki/SKILL.md).

## Criar e validar um agente-produto

Quando a especificação já estiver aprovada, crie o scaffold e valide a estrutura:

```bash
python3 tools/create-agent-product.py ../meu-agente \
  --product-name "Meu Agente" \
  --description "Papel e fronteira do agente." \
  --domain "Domínio do agente"

python3 tools/validate-agent-product.py ../meu-agente
```

Para criar a partir de uma especificação aprovada, use:

```bash
python3 tools/create-agent-product-from-spec.py \
  caminho/agent-product-spec.md ../meu-agente
```

O scaffold cria a casa operacional e os contratos iniciais. Ele não cria conhecimento de domínio nem ativa automaticamente o produto.

Para revisar melhorias arquiteturais, use [`reviewing-agent-architecture`](skills/reviewing-agent-architecture/SKILL.md). Separe a análise (`review`) da implementação (`apply`) e só aplique mudanças depois da aprovação correspondente.

## Escolha a menor forma operacional suficiente

Nem toda fonte merece promoção, nem toda boa ideia precisa virar uma skill, e nem todo conhecimento precisa virar um agente completo.

```text
nota
-> method-wiki
-> skill / workflow
-> assistente leve
-> operador estruturado
-> sistema de domínio
-> plataforma multi-superfície
```

A decisão deve considerar o uso recorrente, o output esperado, o estado que precisa ser mantido e a fronteira do produto.

## Estrutura do repositório

| Caminho | Papel |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | Instruções canônicas para agentes que trabalham no repositório |
| [`CLAUDE.md`](CLAUDE.md) | Ponto de entrada compatível para instruções de agentes |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Arquitetura e contratos entre camadas |
| [`FRAMEWORK.md`](FRAMEWORK.md) | Ciclo completo da refinaria |
| [`ROADMAP.md`](ROADMAP.md) | Módulos em aberto e direção de evolução |
| [`frameworks/`](frameworks/) | Modelos conceituais e critérios de decisão |
| [`schemas/`](schemas/) | Contratos de estrutura para notas e artefatos |
| [`templates/`](templates/) | Arquivos-base reutilizáveis |
| [`skills/`](skills/) | Procedimentos executáveis por agentes |
| [`tools/`](tools/) | Scripts utilitários locais |
| [`examples/`](examples/) | Exemplos de destilação e uso |
| [`agent_creator/`](agent_creator/) | Materialização e validação de Agent Products candidatos |

## Regra de ouro

Fonte bruta não entra diretamente no agente.

Ela passa por biblioteca, destilação e decisão de promoção antes de virar conhecimento canônico, método ou operação.
