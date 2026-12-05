---
title: "Lab 02 — Carga da landing"
subtitle: "Projeto ZanonPharma · Databricks Free + Power BI · executado em 30/11/2026 · versão 2"
author: "Gerson Zanon"
---

# Objetivo e resultado

**Objetivo:** levar os 3.322 CSVs do projeto para o Databricks pelos 29 zips, extrair os arquivos no volume `landing.arquivos` e provar, arquivo a arquivo, que tudo chegou igual ao manifesto gerado na origem (linhas, bytes e SHA-256).

**Resultado:** os 3.322 arquivos estão em `landing.arquivos`, todos iguais ao manifesto: 0 faltando, 0 sobrando, 0 divergentes e 14.317.758 linhas de dados. O resultado da conferência ficou gravado na tabela `zanonpharma.meta.landing_conferencia`. Houve duas ocorrências no Bloco 2.2, ambas resolvidas no próprio lab. Depois de uma revisão de código, o notebook ganhou a **versão 2** (quality gate com parada, proteção contra caminhos inseguros, duplicidade checada antes da extração, leitura em blocos, status de erro de leitura e histórico das execuções), executada no mesmo dia com o mesmo resultado: 3.322 arquivos OK.

| Bloco | Recurso | Objetivo | Resultado | O que ficou provado |
|---|---|---|---|---|
| 2.1 | Upload para o volume `landing.zips` | Ter os 29 zips e o manifesto no Databricks, sem arquivo truncado | OK | 29 zips, 151.004.118 bytes (igual à pasta), todos íntegros pelo CRC; manifesto no volume |
| 2.2 | Extração por Python (`zipfile`) | Colocar os CSVs em `landing.arquivos` no mesmo caminho do manifesto | OK, com 2 correções | 26 pastas, 3.322 arquivos extraídos em 127 s, nenhum repetido entre zips |
| 2.3 | Conferência com o manifesto | Provar que cada arquivo chegou inteiro e sem alteração antes da bronze | OK | 3.322 OK em linhas, bytes e SHA-256; 14.317.758 linhas; resultado em `meta.landing_conferencia` |
| 2.4 | Documentação | Registrar o lab para continuidade e consulta | OK | Apostila e resumos |
| v2 | Revisão de código | Tornar a carga segura, auditável e pronta para rodar num Job | OK | Quality gate com 0 problemas; 3.322 OK em 71 s; histórico com as 2 execuções em `meta.landing_conferencia` |

**Arquivos do lab:** `notebooks\lab02_carga_landing` (versão 2; `.ipynb` para importar; `.py` para leitura), `docs\Lab02_Roteiro.md`, `meta\manifesto_arquivos.csv` e `Resumo_lab02.docx`. No Databricks, a versão 1 ficou como `lab02_carga_landing_v1`.

As seções dos Blocos 2.1 a 2.3 abaixo registram a **versão 1**, como foi executada; a seção "Versão 2" registra as melhorias e a nova execução.

# Bloco 2.1 — Upload dos zips e do manifesto

**Como fazer:** em **Workspace** → **Home** → `zanonpharma` → ⋮ → **Import** → **File**, importar `lab02_carga_landing.ipynb`. Em **Catalog** → `zanonpharma` → `landing` → **Volumes** → `zips` → **Upload to this volume**, enviar os 28 zips que faltavam (o `dados_carga_inicial_regras_01.zip` já estava lá desde o Bloco 1.4) e, num segundo envio, o `meta\manifesto_arquivos.csv`. Depois, rodar a célula do Bloco 2.1.

A célula lista os zips com o tamanho em bytes e roda o `testzip()` de cada um, que lê o zip inteiro e confere o CRC de cada arquivo. Assim, um upload interrompido aparece aqui, e não no meio da extração.

**Checkpoint:** `Zips no volume: 29 | bytes: 151.004.118 | íntegros: 29` e `Manifesto no volume: True`.

![Zips no volume (1/2)](prints/lab02/lab02_b21_zips_1.png)

![Zips no volume (2/2) e total](prints/lab02/lab02_b21_zips_2.png)

# Bloco 2.2 — Extração para `landing.arquivos`

**Como fazer:** rodar a célula do Bloco 2.2. Ela cria as pastas de destino, extrai os 29 zips (8 em paralelo) e conta o que ficou gravado no volume. A contagem é feita no volume, e não na lista dos zips, para mostrar o que de fato está lá.

**Ocorrência 1 — `FileExistsError`:** na primeira execução, a extração parou no segundo zip com `FileExistsError: ... /landing/arquivos/dados/carga_inicial/crm`. Os zips `crm_01` e `crm_02` foram extraídos ao mesmo tempo e os dois tentaram criar a mesma pasta. O segundo encontrou a pasta recém-criada e parou. É uma disputa entre extrações paralelas, mais provável num volume (que grava pela rede) do que num disco local. **Correção:** a célula passou a criar antes, em sequência, as 26 pastas de destino, e só depois extrai em paralelo. Os arquivos gravados em parte foram sobrescritos na nova execução.

![Primeira execução: FileExistsError](prints/lab02/lab02_b22_erro_1a_execucao.png)

![Extração corrigida (1/2)](prints/lab02/lab02_b22_extracao_1.png)

**Ocorrência 2 — um arquivo a mais:** a extração corrigida terminou em 127 s com 3.322 arquivos nos zips, mas 3.323 no volume. O diagnóstico (arquivos no volume que não vieram de nenhum zip) mostrou que era o `manifesto_arquivos.csv`, enviado também para a raiz de `landing.arquivos`. A cópia foi removida (a de `landing.zips` continua) e a contagem foi refeita. Sem essa correção, o Bloco 2.3 teria marcado o arquivo como SOBRANDO, e o Auto Loader do Lab 3 o leria como fonte de dados.

![Extração corrigida (2/2): 3.323 no volume](prints/lab02/lab02_b22_extracao_2.png)

![Diagnóstico: o arquivo a mais é o manifesto](prints/lab02/lab02_b22_diagnostico_manifesto.png)

**Checkpoint:** `Pastas de destino: 26`, `Arquivos nos zips: 3.322 | repetidos entre zips: 0` e, depois da remoção, `Arquivos extraídos em /Volumes/zanonpharma/landing/arquivos: 3.322` e `Arquivos a mais: []`.

![Recontagem após remover a cópia do manifesto](prints/lab02/lab02_b22_recontagem.png)

Os arquivos ficam em `/Volumes/zanonpharma/landing/arquivos/dados/carga_inicial/<sistema>/` e `/Volumes/zanonpharma/landing/arquivos/dados/lotes/<AAAA-MM>/<sistema>/`, o mesmo caminho da coluna `arquivo` do manifesto.

# Bloco 2.3 — Conferência com o manifesto

**Como fazer:** rodar a célula **Bloco 2.3 - Conferência** e depois a célula **Bloco 2.3 - Resumo**.

A conferência lê cada arquivo uma vez e calcula três medidas:

- **bytes:** o tamanho exato;
- **SHA-256:** a "impressão digital" do conteúdo, que muda se um único caractere mudar;
- **linhas de dados:** registros sem o cabeçalho, contados com o leitor de CSV e o separador de cada arquivo (vírgula, ou ponto e vírgula no layout novo do DIST12, problema I2). Assim, um campo com quebra de linha entre aspas não é contado como duas linhas.

Cada arquivo recebe um status: OK, FALTANDO (está no manifesto e não no volume), SOBRANDO (está no volume e não no manifesto) ou DIVERGENTE (com a medida que não bateu). O resultado vai para `zanonpharma.meta.landing_conferencia`, com o zip de origem e a data e hora da conferência.

**Checkpoint:** `Arquivos no manifesto: 3.322 | lidos no volume: 3.322`, `OK: 3.322 | faltando: 0 | sobrando: 0 | divergentes: 0`, `Linhas de dados: manifesto 14.317.758 | lidas 14.317.758` e `CHECKPOINT OK`, em 52 s.

![Conferência com o manifesto](prints/lab02/lab02_b23_conferencia.png)

O resumo mostra as 26 combinações de lote e sistema, com `ok` igual a `arquivos` e `linhas_lidas` igual a `linhas_manifesto` em todas.

| Lote | Arquivos |
|---|---|
| carga_inicial | 3.015 |
| lotes/2026-10 | 102 |
| lotes/2026-11 | 104 |
| lotes/2026-12 | 101 |
| **Total** | **3.322** |

![Resumo por lote e sistema (1/2)](prints/lab02/lab02_b23_resumo_1.png)

![Resumo por lote e sistema (2/2)](prints/lab02/lab02_b23_resumo_2.png)

![Arquivos com problema: nenhum](prints/lab02/lab02_b23_resumo_3_sem_problemas.png)

# Versão 2 — melhorias da revisão de código

Depois da versão 1, o código passou por uma revisão com dez sugestões. Seis foram aplicadas no próprio Lab 2; as outras quatro ficaram para os labs em que já estavam previstas.

| # | Melhoria | Como ficou na versão 2 | Ganho |
|---|---|---|---|
| 3 | Bloquear após falha de integridade | O Bloco 2.1 junta todos os problemas e, se houver algum, para com erro (`QUALITY GATE NOK`); nada é extraído | Confiabilidade |
| 4 | Caminhos inseguros (Zip Slip) | Só caminhos relativos que ficam dentro de `landing.arquivos` são aceitos | Segurança |
| 5 | Duplicidade antes da extração | Mesmo caminho em dois zips rejeita a carga no gate | Integridade |
| — | Landing sem arquivos estranhos | Arquivo em `landing.arquivos` que não veio dos zips rejeita a carga (lição da ocorrência 2) | Integridade |
| 1 | Leitura em streaming | Extração e conferência em blocos de 1 MB; bytes, SHA-256 e linhas numa só leitura | Escalabilidade |
| 2 | Tratamento de exceções | Na conferência, um arquivo ilegível vira `ERRO_LEITURA`, com a mensagem na coluna `erro`, sem parar os demais; no gate e na extração, a regra é parar | Resiliência |
| 8 | Histórico com `id_execucao` | A tabela passa de `overwrite` para `append`; a execução da versão 1 recebeu o id `v1_<data e hora>`; a última célula mostra o histórico e para com erro se o checkpoint for NOK | Auditoria |
| 6 e 7 | Parâmetros e logging | Lab 33 (Jobs), junto com a carga incremental (só os zips novos) | — |
| 9 e 10 | Módulos e testes automatizados | Lab 42 (módulos Python, pytest e CI/CD) | — |

**Testes antes de ir para o Databricks:** com os dados reais, o caminho normal deu 3.322 OK. Também foram simulados zip corrompido, zip truncado, caminho `../`, caminho repetido, manifesto copiado na landing e manifesto ausente (todos barrados no gate, sem extrair nada), além de um arquivo ilegível e um divergente (`ERRO_LEITURA` e `DIVERGENTE`, com CHECKPOINT NOK).

**Como fazer:** no Workspace, renomear o notebook antigo para `lab02_carga_landing_v1` (⋮ → **Rename**), importar a versão 2 e rodar as quatro células na ordem. Os zips e o manifesto já estavam no volume.

**Bloco 2.1 — Quality gate:** 29 zips, 151.004.118 bytes, 3.322 arquivos nos zips e no manifesto, `Problemas encontrados: 0` e `QUALITY GATE OK`. Isso também confirma que a landing não tinha mais nenhum arquivo estranho.

![Versão 2: quality gate sem problemas](prints/lab02/lab02_v2_b21_quality_gate.png)

**Bloco 2.2 — Extração:** 3.322 arquivos extraídos e `Arquivos a mais no volume: []`, em 140 s (127 s na versão 1; a diferença vem da gravação arquivo a arquivo em blocos).

![Versão 2: extração](prints/lab02/lab02_v2_b22_extracao.png)

**Bloco 2.3 — Conferência:** execução `20261130_120921_e7d6b1` com `OK: 3.322 | faltando: 0 | sobrando: 0 | divergentes: 0 | erro de leitura: 0`, 14.317.758 linhas e `CHECKPOINT OK`, em 71 s (52 s na versão 1: é o custo de ler em blocos, em troca de memória constante).

![Versão 2: conferência](prints/lab02/lab02_v2_b23_conferencia.png)

![Versão 2: resumo por lote e sistema e arquivos com problema (nenhum)](prints/lab02/lab02_v2_b23_resumo.png)

**Histórico:** duas execuções em `meta.landing_conferencia`, cada uma com 3.322 arquivos, 3.322 OK e 14.317.758 linhas, e a linha final `CHECKPOINT OK · execução 20261130_120921_e7d6b1`. O id da versão 1 (`v1_20261130_131346`) foi montado a partir da `data_conferencia`, que fica em UTC (10h13 em Brasília); os ids da versão 2 usam a hora de Brasília. É só um rótulo: a ordem do histórico vem da `data_conferencia`.

![Versão 2: histórico das execuções](prints/lab02/lab02_v2_b23_historico.png)

# Decisões e achados

| Tema | Decisão ou achado |
|---|---|
| Caminho na landing | `landing.arquivos/dados/...`, igual à coluna `arquivo` do manifesto, para conferir sem de-para de caminhos |
| Manifesto | Fica em `landing.zips`, junto com os zips; `landing.arquivos` só guarda o que veio dos zips |
| Extração em paralelo | Pastas criadas antes, em sequência; só a gravação dos arquivos roda em paralelo |
| Integridade | Três níveis: CRC dos zips (2.1), contagem no volume (2.2) e linhas, bytes e SHA-256 de cada arquivo (2.3) |
| Contagem de linhas | Leitor de CSV com o separador de cada arquivo, e não contagem de quebras de linha |
| Evidência | `meta.landing_conferencia` guarda o resultado por arquivo e por execução (`id_execucao`, `append`), com data e hora |
| Quality gate (v2) | Zip corrompido, manifesto ausente, caminho inseguro, caminho repetido ou arquivo estranho na landing param a execução antes da extração |
| Erros (v2) | Gate e extração param (fail-fast); na conferência, o erro de um arquivo vira `ERRO_LEITURA` e os demais seguem |
| Memória (v2) | Leitura e gravação em blocos de 1 MB; custo de ~20 s a mais na conferência |
| Próximas evoluções | Parâmetros, logging e carga incremental no Lab 33; módulos e testes no Lab 42 |
| Notebooks | A primeira linha de cada célula de código indica o bloco do roteiro (ex.: `# Bloco 2.2 — Extração...`) |

# Resumo para o README

Lab 2: carga da landing pelos 29 zips (151 MB) enviados ao volume `landing.zips` e extraídos por Python para `landing.arquivos`. Os 3.322 arquivos e as 14.317.758 linhas foram conferidos com o manifesto da origem (linhas, bytes e SHA-256), com 0 faltando, 0 sobrando e 0 divergentes, e o resultado ficou em `meta.landing_conferencia`. No caminho, foram corrigidas uma condição de corrida na extração em paralelo e uma cópia do manifesto que tinha ido para a landing. A versão 2, feita após revisão de código, acrescentou quality gate com parada, proteção contra Zip Slip, checagem de duplicidade, leitura em streaming, status de erro de leitura e histórico das execuções por `id_execucao`.
