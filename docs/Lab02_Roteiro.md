# Lab 02 — Carga da landing (ZanonPharma) · versão 2

**Objetivo:** levar os 3.322 CSVs para o Databricks pelos 29 zips, extrair os arquivos no volume `landing.arquivos` e provar, arquivo a arquivo, que tudo chegou igual ao manifesto (linhas, bytes e SHA-256), guardando o resultado de cada execução.

**Arquivos usados (pasta `ZanonPharma`):**
- `notebooks\lab02_carga_landing` (.ipynb para importar / .py para leitura) — versão 2
- `zips\` (29 zips, 151.004.118 bytes)
- `meta\manifesto_arquivos.csv`

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 2.X OK" ou "NOK" com print.

**Versão 2 (30/11/2026):** a primeira execução (versão 1) foi concluída com 3.322 arquivos OK. A versão 2 aplica as melhorias de revisão de código: quality gate que para a execução, validação dos caminhos dentro dos zips (Zip Slip), duplicidade checada antes da extração, leitura em blocos (streaming), status `ERRO_LEITURA` e histórico das execuções por `id_execucao`. Os zips e o manifesto já estão no volume; não é preciso enviar nada de novo.

---

## Bloco 2.1 — Quality gate
1. **Workspace** → **Home** → pasta `zanonpharma` → no notebook `lab02_carga_landing`, botão de três pontos (⋮) → **Rename** → `lab02_carga_landing_v1` (fica como histórico).
2. Na pasta `zanonpharma`: ⋮ → **Import** → **File** → arraste `notebooks\lab02_carga_landing.ipynb` (versão 2) → **Import**.
3. Abra o `lab02_carga_landing`, confira que o compute é **Serverless** e rode só a célula **Bloco 2.1**.

A célula confere: integridade (CRC) de cada zip, presença e colunas do manifesto, caminhos seguros dentro dos zips, nenhum caminho repetido entre zips e nenhum arquivo estranho em `landing.arquivos`. Se houver qualquer problema, ela **para com erro** (`QUALITY GATE NOK`) e nada é extraído.

**Checkpoint:** `id_execucao: AAAAMMDD_HHMMSS_xxxxxx`, `Zips no volume: 29 | bytes: 151.004.118 | arquivos nos zips: 3.322`, `Manifesto no volume: True | arquivos no manifesto: 3.322`, `Problemas encontrados: 0` e `QUALITY GATE OK`.

## Bloco 2.2 — Extração para `landing.arquivos`
Rode a célula **Bloco 2.2**. Ela cria as 26 pastas, extrai arquivo a arquivo (em blocos de 1 MB) só os caminhos aprovados no 2.1 e conta o que ficou gravado no volume. Os arquivos da versão 1 são sobrescritos com o mesmo conteúdo.

**Checkpoint:** `Pastas de destino: 26`, `Arquivos nos zips: 3.322`, `Arquivos extraídos em /Volumes/zanonpharma/landing/arquivos: 3.322` e `Arquivos a mais no volume: []`.

## Bloco 2.3 — Conferência com o manifesto
1. Rode a célula **Bloco 2.3 - Conferência**. Ela lê cada arquivo em blocos, calcula bytes, SHA-256 e linhas de dados e **acrescenta** o resultado em `zanonpharma.meta.landing_conferencia` com o `id_execucao`. Na primeira execução da versão 2, a tabela ganha as colunas `id_execucao` e `erro`, e as linhas da versão 1 recebem o id `v1_<data e hora da conferência>`.
2. Rode a célula **Bloco 2.3 - Resumo, histórico e checkpoint final**.

**Checkpoint:**
- `OK: 3.322 | faltando: 0 | sobrando: 0 | divergentes: 0 | erro de leitura: 0`
- `Linhas de dados: manifesto 14.317.758 | lidas 14.317.758` e `CHECKPOINT OK`
- Resumo por lote desta execução: carga_inicial 3.015, lotes/2026-10 102, lotes/2026-11 104, lotes/2026-12 101; tabela de problemas vazia.
- Histórico com **2 execuções**: a `v1_...` e a nova, cada uma com 3.322 arquivos e 3.322 OK.
- Última linha: `CHECKPOINT OK · execução <id_execucao>`.

## Bloco 2.4 — Documentação
Claude atualiza a apostila `Lab02_Carga_Landing.docx` e o resumo dos labs (Word e Excel fechados antes).

---

### Se der NOK
- **2.1 com `QUALITY GATE NOK`:** a lista de problemas diz o que corrigir (zip corrompido: envie de novo; manifesto ausente: envie para `landing.zips`; arquivo estranho na landing: apague-o no volume). Depois rode o 2.1 de novo.
- **2.3 com `CHECKPOINT NOK`:** mande o print da tabela de arquivos com problema (colunas `status` e `erro`).
- **Histórico da versão 1 (30/11):** 1ª execução do 2.2 com `FileExistsError` (dois zips criando a mesma pasta em paralelo; corrigido criando as pastas antes) e uma cópia do manifesto em `landing.arquivos` (removida; na versão 2 o quality gate pega isso antes da extração).
