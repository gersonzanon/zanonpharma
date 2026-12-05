# Lab 03 — Bronze com Auto Loader (ZanonPharma)

**Objetivo:** carregar os arquivos de `landing.arquivos` na camada bronze com o Auto Loader, **como chegaram** (todas as colunas como STRING, mais a linhagem), barrar na quarentena os arquivos com layout fora do contrato e provar, arquivo a arquivo, que as linhas da bronze são iguais às do manifesto.

**Arquivos usados (pasta `ZanonPharma`):**
- `notebooks\lab03_bronze` (.ipynb para importar / .py para leitura)
- No Databricks: `landing.arquivos` (3.322 CSVs), `landing.zips/manifesto_arquivos.csv` e `meta.landing_conferencia` (Lab 2)

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 3.X OK" ou "NOK" com print.

**O que o lab cria:**
| Objeto | Conteúdo |
|---|---|
| `meta.bronze_layout` | Contrato de layout vigente: 50 tabelas bronze, com padrão do nome, layout, parceiros, separador e cabeçalho esperado |
| Volume `meta.checkpoints` | Checkpoints do Auto Loader (`bronze/<tabela>`) |
| `bronze.<tabela>` (50) | Uma tabela por família de arquivo e, nos distribuidores, por layout (`dist_sellout_l1` a `l5`, `dist_estoque_l1` a `l4`) |
| `bronze.quarentena_layout` | Arquivos barrados, com o cabeçalho esperado, o encontrado e o motivo (histórico por `id_execucao`) |
| `meta.bronze_conferencia` | Conferência bronze × manifesto por arquivo (histórico por `id_execucao`) |

---

## Bloco 3.1 — Pré-requisito e contrato de layout
1. **Workspace** → **Home** → pasta `zanonpharma` → botão de três pontos (⋮) → **Import** → **File** → arraste `notebooks\lab03_bronze.ipynb` → **Import**.
2. Abra o `lab03_bronze`, confira que o compute é **Serverless** e rode só a célula **Bloco 3.1**.

A célula confere que a última execução de `meta.landing_conferencia` (Lab 2) está toda OK, classifica cada arquivo do manifesto em exatamente uma tabela bronze, grava o contrato em `meta.bronze_layout` e cria o volume `meta.checkpoints`. Se algum arquivo ficar sem contrato (ou com dois), ela **para com erro** e nada é carregado.

**Checkpoint:**
- `Última conferência da landing: 20261130_120921_e7d6b1 | arquivos: 3.322 | OK: 3.322`
- `Arquivos no manifesto: 3.322 | com contrato: 3.322 | linhas: 14.317.758`
- `Tabelas bronze no contrato: 50 -> auditorias 2, crm 15, distribuidores 10, planejamento 2, regras 3, relatorios 2, sap 10, workday 6`
- `Problemas encontrados: 0` e `CONTRATO OK`

## Bloco 3.2 — Roteamento e quarentena de layout
Rode a célula **Bloco 3.2**. Ela lê só o cabeçalho de cada arquivo e compara com o contrato (separador e colunas, na ordem). O que não bate vai para `bronze.quarentena_layout`, com o motivo, e não entra na bronze. O arquivo continua na landing, para ser carregado depois que o contrato for ajustado (Lab 15).

**Checkpoint:**
- `Arquivos com contrato: 3.322 | aprovados para a bronze: 3.310 | em quarentena: 12` e `Linhas em quarentena: 9.026`
- 6 arquivos `sellout_DIST12_202607` a `202612` com o motivo: separador `,` esperado, `;` encontrado; colunas que faltam `cnpj_farmacia, ean, ano_mes, quantidade, valor_venda`; colunas novas `CNPJ, COD_BARRAS, DATA, QTD, VLR` (é o **I2** do gabarito).
- 6 arquivos `estoque_DIST12_202607` a `202612` com o motivo: separador `,` esperado, `;` encontrado (mesmas colunas).

> **Achado do teste local (fora do gabarito):** quando muda o layout, o DIST12 passa a mandar também o **estoque** com `;`. O gabarito (I2) cita só os 6 arquivos de sell out. Pelo contrato, o DIST12 é L1 (separador vírgula), e por isso os 6 de estoque também vão para a quarentena. Fica registrado como desvio D2 (o gabarito do I2 será completado; o resultado do lab não muda).

## Bloco 3.3 — Auto Loader: landing → bronze
Rode a célula **Bloco 3.3**. Para cada uma das 50 tabelas, um stream do Auto Loader (`cloudFiles`, CSV) lê só a família de arquivos (filtro de nome), com o separador e o schema do contrato (tudo STRING), filtra os arquivos aprovados no 3.2, acrescenta `_arquivo`, `_lote`, `_dt_carga`, `_id_execucao` e `_rescued_data` e grava em `bronze.<tabela>` com `trigger(availableNow=True)`. Roda 4 tabelas ao mesmo tempo; deve levar alguns minutos.

**Checkpoint:** 50 linhas `bronze.<tabela> ... arquivos  N s`, `Tabelas carregadas: 50 de 50` e `AUTO LOADER OK`.

> Se der erro de concorrência entre streams, troque `PARALELO_STREAMS = 4` por `1` no Bloco 3.1, rode o 3.1 e o 3.2 de novo e depois o 3.3 (as tabelas que já carregaram não são lidas de novo, por causa do checkpoint).

## Bloco 3.4 — Conferência com o manifesto
1. Rode a célula **Bloco 3.4 - Conferência**. Ela conta as linhas por arquivo em cada tabela bronze (a tabela inteira) e compara com o manifesto. Status possíveis: `OK`, `QUARENTENA`, `FALTANDO`, `SOBRANDO`, `DIVERGENTE`, `TABELA_ERRADA`, `RESGATADO` (linhas em `_rescued_data`) e `QUARENTENA_NA_BRONZE`. O resultado é acrescentado em `meta.bronze_conferencia`.
2. Rode a célula **Bloco 3.4 - Resumo, quarentena, histórico e checkpoint final**.

**Checkpoint:**
- `Arquivos no manifesto: 3.322 | OK na bronze: 3.310 | em quarentena: 12` e `Outros status: nenhum`
- `Linhas: manifesto 14.317.758 | bronze 14.308.732 | quarentena 9.026 | bronze + quarentena 14.317.758`
- `Linhas com _rescued_data: 0`
- `I2 (gabarito): sell out do DIST12 de jul a dez/2026 em quarentena: 6 de 6` e `Outros arquivos em quarentena (fora do I2): 6` (os de estoque do DIST12)
- `CHECKPOINT OK`; tabela de problemas vazia; última linha `CHECKPOINT OK · execução <id_execucao>`.

Linhas esperadas na bronze por sistema:

| Sistema | Arquivos | Linhas |
|---|---|---|
| sap | 787 | 2.807.372 |
| planejamento | 6 | 646.974 |
| workday | 16 | 7.478 |
| crm | 129 | 2.476.231 |
| distribuidores | 2.225 | 5.554.770 |
| auditorias | 72 | 2.811.195 |
| relatorios | 72 | 3.628 |
| regras | 3 | 1.084 |
| **Total** | **3.310** | **14.308.732** |

Destaques por tabela: `sap_faturamento` 707 arquivos e 1.146.074 linhas; `veeva_call2` 1.276.969; `auditoria_prescricao` 2.455.329; `dist_sellout_l1` 319 arquivos (inclui o reenvio do DIST03, I3, que só é deduplicado na silver) e 958.377 linhas; `dist_estoque_l1` 318 arquivos e 339.822 linhas.

## Bloco 3.5 — Documentação
Claude faz a apostila `Lab03_Bronze.docx`, o `Resumo_lab03.docx` e a linha no `resumo_zanonpharma.xlsx` (Word e Excel fechados antes).

---

### Se der NOK
- **3.1 com `PRÉ-REQUISITO/CONTRATO NOK`:** mande o print da lista de problemas.
- **3.3 com `AUTO LOADER NOK`:** mande o print da mensagem de erro da tabela que falhou.
- **3.4 com `CHECKPOINT NOK`:** mande o print da tabela de arquivos com problema. Se for preciso carregar tudo de novo, Claude vai pedir para rodar a célula **Apoio - Recomeçar a bronze** com `CONFIRMAR = True` (apaga só as tabelas bronze do contrato e os checkpoints; a landing e os históricos ficam).
- **Histórico (01/12/2026):** a 1ª execução do 3.4 deu `FALTANDO 3` com as linhas certas: eram 3 arquivos só com cabeçalho (0 linhas no manifesto), que não geram linhas na bronze. Corrigido no notebook (arquivo com 0 linhas e nada na bronze = OK; a conferência apaga a própria execução antes de gravar, para poder ser repetida). A carga não precisou ser refeita.
