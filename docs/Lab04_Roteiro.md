# Lab 04 — Silver de cadastros (ZanonPharma)

**Objetivo:** transformar os cadastros da bronze (SAP, Veeva e Workday, com nomes técnicos) em tabelas silver com nomes de negócio, tipos corretos, histórico (SCD2) e de-para, e encontrar o que não tem cadastro no sell out: CNPJs sem cadastro ou inválidos (I4), médicos duplicados (I5) e EANs sem de-para (I6).

**Arquivos usados (pasta `ZanonPharma`):**
- `notebooks\lab04_silver_cadastros` (.ipynb para importar / .py para leitura)
- No Databricks: tabelas `bronze.*` e `meta.bronze_conferencia` (Lab 3) e `landing.zips/dicionario_dados.csv` (enviado em 01/12/2026)

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 4.X OK" ou "NOK" com print.

**O que o lab cria:**
| Objeto | Conteúdo |
|---|---|
| `meta.dicionario_origem` | Dicionário de dados da origem (377 campos): nome técnico, nome de negócio, tipo, descrição e classificação |
| `silver.produto`, `silver.produto_preco` | Materiais do SAP (155) e condições de preço (ZPF, ZPMC e ZDES) |
| `silver.cliente` | Clientes do SAP em SCD2 |
| `silver.territorio`, `silver.usuario_crm`, `silver.setor_ocupacao`, `silver.produto_crm` | Setores com a hierarquia, usuários do CRM, quem ocupou cada setor e quando, produtos do CRM |
| `silver.farmacia`, `silver.medico` | Contas do Veeva com endereço e setor, em SCD2 |
| `silver.de_para_medico` | Cada conta de médico ligada à conta principal (mesmo CRM + UF) |
| `silver.colaborador`, `silver.colaborador_movimentacao` | Colaboradores (último relatório do Workday) e promoções e transferências |
| `silver.de_para_ean` | EAN do SAP e código do produto nos distribuidores L4 |
| `meta.cnpj_valido(cnpj)` | Função SQL que valida os dígitos verificadores do CNPJ (usada de novo no Lab 5) |
| `meta.cadastro_pendencias` | O que não tem cadastro, por tipo, chave e parceiro (histórico por `id_execucao`) |
| `meta.silver_cadastros_conferencia` | Checagens do checkpoint (histórico por `id_execucao`) |

**SCD2:** a tabela é refeita da bronze a cada execução. O 1º lote cria a versão 1 de cada chave (válida desde a data de criação); os lotes seguintes são aplicados em ordem com `MERGE`: se algum atributo mudou, a versão atual é fechada na data da alteração e a nova é inserida; se só mudou a data de alteração, nada muda. Colunas: `valido_de`, `valido_ate` (9999-12-31 na atual), `atual`, `versao` e `_hash`.

---

## Bloco 4.1 — Pré-requisito e dicionário
1. **Workspace** → **Home** → pasta `zanonpharma` → ⋮ → **Import** → **File** → arraste `notebooks\lab04_silver_cadastros.ipynb` → **Import**.
2. Abra o `lab04_silver_cadastros`, confira que o compute é **Serverless** e rode só a célula **Bloco 4.1**.

A célula confere a última conferência da bronze, grava o dicionário em `meta.dicionario_origem` e cria uma view de trabalho por cadastro (`stg_<tabela>`) com os nomes de negócio. Se alguma coluna da bronze não tiver tradução no dicionário, ela **para com erro** e nada é gravado na silver.

**Checkpoint:**
- `Última conferência da bronze: 20261201_204643_02a185 | arquivos: 3.322 | OK ou quarentena: 3.322`
- 13 linhas `stg_...`: sap_material 18 colunas e 155 linhas · sap_condicoes_preco 10 e 1.825 · sap_cliente 16 e 62 · veeva_account 19 e 23.145 · veeva_address 8 e 23.025 · veeva_account_territory_loader 3 e 23.025 · veeva_territory2 5 e 1.688 · veeva_user 8 e 2.761 · veeva_user_territory2_association 6 e 2.898 · veeva_product 6 e 78 · workday_worker_report 18 e 2.773 · workday_job_change_events 9 e 37 · regras_de_para_ean_distribuidor 5 e 775
- `Dicionário: 377 campos gravados em zanonpharma.meta.dicionario_origem`, `Problemas encontrados: 0` e `DICIONÁRIO OK`

## Bloco 4.2 — SAP
Rode a célula **Bloco 4.2**.

**Checkpoint:**
- `silver.produto 155 linhas` e `silver.produto_preco 1.825 linhas`
- `silver.cliente 61 linhas | 60 atuais | 2 lotes aplicados`
- Tabela com um cliente só, o `0001000035` (REDE10): versão 1 em Ribeirão Preto, de 2012-03-15 a 2026-11-09, e versão 2 em Sorocaba, de 2026-11-09 a 9999-12-31 (atual). O `0001000012` (DIST12) também veio no lote de novembro, mas só com a data de alteração: não gera versão.

## Bloco 4.3 — Estrutura do CRM
Rode a célula **Bloco 4.3**. Território, usuários e ocupação vêm completos em cada lote; vale o último (dez/2026).

**Checkpoint:** `silver.territorio 422`, `silver.usuario_crm 708`, `silver.setor_ocupacao 744` e `silver.produto_crm 78`. Na tabela por tipo: Visitação médica 300, Trade 80, Distrito 30, Regional 6 e Key Account 6, todos com `sem_regional` e `setor_sem_distrito` iguais a 0.

## Bloco 4.4 — Farmácias e médicos
Rode a célula **Bloco 4.4**. As contas do Veeva ganham endereço principal (cidade, UF, CEP e região da auditoria) e setor. Os médicos mudam de decil nos lotes de out, nov e dez/2026.

**Checkpoint:**
- `silver.farmacia 8.000 linhas | 8.000 atuais | 1 lote(s) aplicado(s)`
- `silver.medico 15.134 linhas | 15.025 atuais | 4 lote(s) aplicado(s)`: 109 versões novas (38 em out, 35 em nov e 36 em dez). Nos lotes vieram 120 contas, mas 11 só com a data de alteração nova, sem mudança de atributo.
- `silver.de_para_medico 15.025 linhas | contas duplicadas ligadas ao principal: 25` (I5)
- Tabela de versões: versão 1 com 15.025 e versão 2 com 109.
- Tabela de duplicadas (10 primeiras): mesmo CRM e UF; a duplicada tem o nome sem acento e um sobrenome só; a principal tem o `id_externo` (HCP-...).

## Bloco 4.5 — Workday
Rode a célula **Bloco 4.5**.

**Checkpoint:** `silver.colaborador 711 linhas` (410 ativos e 301 desligados; primeira admissão em 2008-12-22) e `silver.colaborador_movimentacao 37 linhas` (26 Transfer e 11 Promotion, de 2024-02-29 a 2026-12-06).

## Bloco 4.6 — De-para e pendências
Rode a célula **Bloco 4.6**. Ela cria a função `meta.cnpj_valido`, o `silver.de_para_ean` e cruza o sell out da bronze (L1 a L5, sem os arquivos em quarentena) com os cadastros.

**Checkpoint:** `silver.de_para_ean 930 linhas` e a tabela de pendências:

| codigo_gabarito | tipo | chaves | parceiros | desde | linhas | unidades |
|---|---|---|---|---|---|---|
| I4 | CNPJ_INVALIDO | 15 | 1 | 202508 | 3.971 | 285.165 |
| I4 | CNPJ_SEM_CADASTRO | 40 | 2 | 202506 | 3.040 | 62.935 |
| I5 | MEDICO_DUPLICADO | 25 | 0 | — | — | — |
| I6 | EAN_SEM_DEPARA | 3 | 1 | 202501 | 2.064 | 139.264 |

Não deve aparecer a linha `CODIGO_DIST_SEM_DEPARA` (todos os códigos dos distribuidores L4 têm de-para).

## Bloco 4.7 — Conferência e checkpoint
Rode a célula **Bloco 4.7**. Ela faz 32 checagens e grava o resultado em `meta.silver_cadastros_conferencia`:
- **SCD2** (cliente, farmácia e médico): chaves atuais = chaves na bronze, uma versão atual por chave e vigências sem buraco nem sobreposição.
- **Linhas:** cada cadastro de foto tem as linhas do último lote da bronze; movimentações = movimentações distintas.
- **Integridade:** EAN sem repetição, de-para de distribuidor que bate com o SAP, hierarquia completa, contas com setor e endereço, ocupação e usuários ligados ao Workday.
- **Gabarito:** I4 (40 = 20 + 20, 15 inválidos, desde 202506 e 202508), I5 (25, com id externo vazio) e I6 (3 EANs do DIST18, 139.264 caixas).

**Checkpoint:** `Checagens: 32 | OK: 32 | NOK: 0` e `CHECKPOINT OK · execução <id_execucao>`.

## Bloco 4.8 — Documentação
Claude faz a apostila `Labs\Lab04_Silver_Cadastros.docx` (e `docs\Lab04_Silver_Cadastros.md`), o `Resumo_Labs\Resumo_lab04.docx` e a linha no `resumo_zanonpharma.xlsx` (Word e Excel fechados antes).

---

### Se der NOK
- **4.1 com `PRÉ-REQUISITO/DICIONÁRIO NOK`:** mande o print da lista de problemas (se for `DICIONÁRIO` ou arquivo não encontrado, confira o upload do `dicionario_dados.csv` em `landing.zips`).
- **Erro de SQL em qualquer bloco:** mande o print da mensagem; o bloco pode ser rodado de novo depois da correção (as tabelas são refeitas).
- **4.7 com `CHECKPOINT NOK`:** mande o print da tabela de checagens (colunas `esperado` e `encontrado`).
