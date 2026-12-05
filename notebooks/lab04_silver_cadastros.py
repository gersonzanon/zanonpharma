# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 04 · Silver de cadastros (ZanonPharma)
# MAGIC Os cadastros que estão na bronze, com os nomes técnicos do SAP, do Veeva e do Workday, viram tabelas **silver** com **nomes de negócio** (pelo `dicionario_dados.csv`), **tipos corretos**, **histórico (SCD2)** onde o cadastro muda e **de-para** de produto (EAN) e de médico (CRM). No fim, os cadastros são cruzados com o sell out da bronze para achar o que não tem cadastro: os problemas plantados I4, I5 e I6.
# MAGIC Rode uma célula por vez e mande o print do resultado de cada bloco.
# MAGIC
# MAGIC | Bloco | Pergunta |
# MAGIC |---|---|
# MAGIC | 4.1 | A bronze está conferida (Lab 3) e o dicionário cobre todas as colunas dos cadastros? Se não, a execução **para aqui**. |
# MAGIC | 4.2 | Produtos, preços e clientes do SAP estão na silver, com tipos e histórico do cliente (SCD2)? |
# MAGIC | 4.3 | Setores (com a hierarquia), usuários do CRM, ocupação dos setores e produtos do CRM estão na silver? |
# MAGIC | 4.4 | Farmácias e médicos estão na silver, com endereço, setor e histórico (SCD2)? Os médicos duplicados foram ligados ao cadastro principal? |
# MAGIC | 4.5 | Colaboradores e movimentações do Workday estão na silver? |
# MAGIC | 4.6 | O de-para de EAN está montado e as pendências de cadastro (I4, I5 e I6) foram registradas em `meta.cadastro_pendencias`? |
# MAGIC | 4.7 | Os cadastros estão consistentes e as pendências batem com o gabarito? A célula falha se o checkpoint for NOK. |
# MAGIC
# MAGIC Linguagem: Python + SQL · Compute: Serverless · Tabelas sempre com o nome completo `zanonpharma.`

# COMMAND ----------

# DBTITLE 1,Bloco 4.1 - Pré-requisito e dicionário de dados (meta.dicionario_origem)
# Bloco 4.1 — Pré-requisito e dicionário de dados (meta.dicionario_origem)
# ============================================================
import csv, uuid, time
from datetime import datetime, timezone, timedelta
from pyspark.sql import types as T, functions as F

# Parâmetros (no Lab 33 viram parâmetros do Job)
CATALOGO      = "zanonpharma"
DICIONARIO    = "/Volumes/zanonpharma/landing/zips/dicionario_dados.csv"
T_BRONZE_CONF = "zanonpharma.meta.bronze_conferencia"
T_DICIONARIO  = "zanonpharma.meta.dicionario_origem"
T_PENDENCIAS  = "zanonpharma.meta.cadastro_pendencias"
T_CONFERENCIA = "zanonpharma.meta.silver_cadastros_conferencia"
B = "zanonpharma.bronze"
S = "zanonpharma.silver"
FIM_VIGENCIA = "DATE'9999-12-31'"

ID_EXECUCAO = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
print("id_execucao:", ID_EXECUCAO)

def fmt(n):
    """Número no padrão brasileiro (1.234.567)."""
    return f"{n:,}".replace(",", ".")

problemas = []

# ---- Pré-requisito: a última conferência da bronze (Lab 3) não tem nada fora de OK e QUARENTENA ----
ultima = spark.sql(f"""
    SELECT id_execucao, COUNT(*) AS arquivos,
           SUM(CASE WHEN status IN ('OK', 'QUARENTENA') THEN 1 ELSE 0 END) AS ok_ou_quarentena
    FROM {T_BRONZE_CONF}
    GROUP BY id_execucao
    ORDER BY MAX(data_conferencia) DESC
    LIMIT 1""").collect()
if not ultima:
    problemas.append(f"PRÉ-REQUISITO: {T_BRONZE_CONF} vazia (rode o Lab 3)")
else:
    u = ultima[0]
    print(f"Última conferência da bronze: {u['id_execucao']} | arquivos: {fmt(u['arquivos'])} | OK ou quarentena: {fmt(u['ok_ou_quarentena'])}")
    if u["arquivos"] != u["ok_ou_quarentena"]:
        problemas.append(f"PRÉ-REQUISITO: a conferência {u['id_execucao']} tem arquivo fora de OK/QUARENTENA")

# ---- Dicionário de dados (vem da origem, junto com o manifesto) ----
with open(DICIONARIO, encoding="utf-8", newline="") as fh:
    leitor = csv.DictReader(fh)
    colunas_dic = ["arquivo", "sistema", "tabela_origem", "campo", "nome_negocio", "tipo", "descricao", "classificacao"]
    faltam = set(colunas_dic) - set(leitor.fieldnames or [])
    dicionario = [r for r in leitor] if not faltam else []
if faltam:
    problemas.append(f"DICIONÁRIO SEM AS COLUNAS: {sorted(faltam)}")

schema_dic = T.StructType([T.StructField(c, T.StringType()) for c in colunas_dic])
(spark.createDataFrame([tuple(r[c] for c in colunas_dic) for r in dicionario], schema_dic)
     .withColumn("data_registro", F.current_timestamp())
     .write.mode("overwrite").option("overwriteSchema", "true").saveAsTable(T_DICIONARIO))

# ---- Tabela bronze -> família do dicionário (só os cadastros deste lab) ----
FAMILIAS = {
    "sap_material":                     "sap_material.csv",
    "sap_condicoes_preco":              "sap_condicoes_preco.csv",
    "sap_cliente":                      "sap_cliente.csv",
    "veeva_account":                    "veeva_account.csv",
    "veeva_address":                    "veeva_address_vod__c.csv",
    "veeva_account_territory_loader":   "veeva_account_territory_loader_vod__c.csv",
    "veeva_territory2":                 "veeva_territory2.csv",
    "veeva_user":                       "veeva_user.csv",
    "veeva_user_territory2_association": "veeva_user_territory2_association.csv",
    "veeva_product":                    "veeva_product_vod__c.csv",
    "workday_worker_report":            "workday_worker_report.csv",
    "workday_job_change_events":        "workday_job_change_events.csv",
    "regras_de_para_ean_distribuidor":  "de_para_ean_distribuidor.csv",
}
LINHAGEM = {"_arquivo", "_lote", "_dt_carga", "_id_execucao", "_rescued_data"}
# Ordem dos lotes: carga_inicial antes de lotes/AAAA-MM
ORDEM_LOTE = "CASE WHEN _lote = 'carga_inicial' THEN '0000-00' ELSE substring(_lote, 7) END"

print()
for tabela, arquivo in FAMILIAS.items():
    traducao = {r["campo"]: r["nome_negocio"] for r in dicionario if r["arquivo"] == arquivo}
    colunas_bronze = [c for c in spark.table(f"{B}.{tabela}").columns if c not in LINHAGEM]
    sem_traducao = [c for c in colunas_bronze if c not in traducao]
    if not traducao or sem_traducao:
        problemas.append(f"SEM TRADUÇÃO: {tabela} -> {sem_traducao or 'família ausente no dicionário'}")
        continue
    selecao = ", ".join(f"`{c}` AS {traducao[c]}" for c in colunas_bronze)
    # View de trabalho: nomes de negócio, ainda em texto, com a linhagem e a ordem do lote
    spark.sql(f"""CREATE OR REPLACE TEMP VIEW stg_{tabela} AS
                  SELECT {selecao}, _arquivo, _lote, {ORDEM_LOTE} AS _ordem_lote
                  FROM {B}.{tabela}""")
    n = spark.table(f"stg_{tabela}").count()
    print(f"stg_{tabela:<36} {len(colunas_bronze):>3} colunas traduzidas  {fmt(n):>7} linhas")

print()
print(f"Dicionário: {fmt(len(dicionario))} campos gravados em {T_DICIONARIO}")
print(f"Problemas encontrados: {len(problemas)}")
for p in problemas:
    print("  -", p)
if problemas:
    raise RuntimeError(f"PRÉ-REQUISITO/DICIONÁRIO NOK: {len(problemas)} problema(s). Nada foi gravado na silver.")
print("DICIONÁRIO OK")

# COMMAND ----------

# DBTITLE 1,Bloco 4.2 - SAP: produto, produto_preco e cliente (SCD2)
# Bloco 4.2 — SAP: produto, produto_preco e cliente (SCD2)
# ============================================================
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {S}")

def data_sap(c):
    """Data do SAP (AAAAMMDD) -> DATE; vazio ou inválido vira nulo."""
    return f"to_date(try_to_timestamp({c}, 'yyyyMMdd'))"

def scd2(destino, origem, chave, atributos, colunas):
    """
    Monta um cadastro SCD2 a partir de uma view com uma linha por chave e por lote.
    - 1º lote: cria a tabela com a versão 1 de cada chave (válida desde a data de criação).
    - Lotes seguintes, em ordem, com MERGE: se os atributos mudaram (hash diferente), fecha a versão
      atual (valido_ate = data da alteração) e insere a nova; se só mudou a data de alteração, nada muda.
    A tabela é refeita da bronze a cada execução (idempotente).
    """
    hash_attr = "sha2(concat_ws('|', " + ", ".join(f"coalesce(cast({a} AS STRING), '~')" for a in atributos) + "), 256)"
    lista = ", ".join(colunas)
    spark.sql(f"""CREATE OR REPLACE TEMP VIEW scd_src AS
                  SELECT {lista}, {hash_attr} AS _hash, _arquivo, _lote, _ordem_lote
                  FROM {origem}
                  QUALIFY row_number() OVER (PARTITION BY {chave}, _ordem_lote ORDER BY data_alteracao DESC NULLS LAST) = 1""")
    lotes = [r[0] for r in spark.sql("SELECT DISTINCT _ordem_lote FROM scd_src ORDER BY 1").collect()]
    spark.sql(f"""CREATE OR REPLACE TABLE {destino} AS
                  SELECT {lista}, _hash, _arquivo, _lote,
                         coalesce(data_criacao, DATE'1900-01-01') AS valido_de,
                         {FIM_VIGENCIA} AS valido_ate, true AS atual, 1 AS versao
                  FROM scd_src WHERE _ordem_lote = '{lotes[0]}'""")
    for lote in lotes[1:]:
        spark.sql(f"""
            MERGE INTO {destino} t
            USING (
                SELECT s.{chave} AS _chave_merge, s.*, coalesce(s.data_alteracao, DATE'1900-01-01') AS _valido_de, 1 AS _versao
                FROM scd_src s WHERE s._ordem_lote = '{lote}'
                UNION ALL
                SELECT CAST(NULL AS STRING) AS _chave_merge, s.*, coalesce(s.data_alteracao, DATE'1900-01-01') AS _valido_de, t.versao + 1 AS _versao
                FROM scd_src s JOIN {destino} t ON s.{chave} = t.{chave} AND t.atual AND t._hash <> s._hash
                WHERE s._ordem_lote = '{lote}'
            ) m
            ON t.{chave} = m._chave_merge AND t.atual
            WHEN MATCHED AND t._hash <> m._hash THEN
                UPDATE SET t.atual = false, t.valido_ate = m._valido_de
            WHEN NOT MATCHED THEN
                INSERT ({lista}, _hash, _arquivo, _lote, valido_de, valido_ate, atual, versao)
                VALUES ({", ".join("m." + c for c in colunas)}, m._hash, m._arquivo, m._lote, m._valido_de, {FIM_VIGENCIA}, true, m._versao)""")
    r = spark.sql(f"SELECT COUNT(*) AS linhas, SUM(CASE WHEN atual THEN 1 ELSE 0 END) AS atuais FROM {destino}").collect()[0]
    return r["linhas"], r["atuais"], len(lotes)

# ---- silver.produto (SAP MARA/MAKT/MVKE) ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.produto AS
SELECT codigo_produto, descricao_curta, descricao_produto, ean, tipo_material, grupo_mercadoria, grupo_preco,
       unidade, molecula, concentracao, forma_farmaceutica,
       try_cast(qtd_embalagem AS INT)   AS qtd_embalagem,
       categoria_regulatoria, classe_terapeutica, atc2, nome_comercial,
       {data_sap('data_lancamento')}    AS data_lancamento,
       {data_sap('data_criacao')}       AS data_criacao,
       _arquivo, _lote
FROM stg_sap_material
QUALIFY row_number() OVER (PARTITION BY codigo_produto ORDER BY _ordem_lote DESC) = 1""")

# ---- silver.produto_preco (SAP A304/A305/KONP): ZPF, ZPMC por produto; ZDES por cliente x grupo de preço ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.produto_preco AS
SELECT tipo_condicao,
       CASE tipo_condicao WHEN 'ZPF' THEN 'Preço fábrica' WHEN 'ZPMC' THEN 'Preço máximo ao consumidor'
                          WHEN 'ZDES' THEN 'Desconto por cliente e grupo de preço' END AS descricao_condicao,
       codigo_produto, codigo_cliente, grupo_preco,
       try_cast(valor_condicao AS DECIMAL(18,2)) AS valor_condicao,
       moeda_ou_percentual,
       try_cast(unidade_preco AS INT)            AS unidade_preco,
       unidade_medida_preco,
       {data_sap('inicio_vigencia')}            AS inicio_vigencia,
       {data_sap('fim_vigencia')}               AS fim_vigencia,
       _arquivo, _lote
FROM stg_sap_condicoes_preco""")

# ---- silver.cliente (SAP KNA1/KNVV) em SCD2: versão nova só quando muda algum atributo ----
spark.sql(f"""
CREATE OR REPLACE TEMP VIEW src_cliente AS
SELECT codigo_cliente, nome_cliente, cnpj, cidade, uf, pais, grupo_contas, grupo_cliente, org_vendas,
       canal_distribuicao, setor_atividade, regional, codigo_parceiro, condicao_pagamento,
       {data_sap('data_criacao')}   AS data_criacao,
       {data_sap('data_alteracao')} AS data_alteracao,
       _arquivo, _lote, _ordem_lote
FROM stg_sap_cliente""")
attr_cliente = ["nome_cliente", "cnpj", "cidade", "uf", "pais", "grupo_contas", "grupo_cliente", "org_vendas",
                "canal_distribuicao", "setor_atividade", "regional", "codigo_parceiro", "condicao_pagamento"]
linhas_cli, atuais_cli, lotes_cli = scd2(f"{S}.cliente", "src_cliente", "codigo_cliente", attr_cliente,
                                         ["codigo_cliente"] + attr_cliente + ["data_criacao", "data_alteracao"])

for t in ["produto", "produto_preco"]:
    print(f"silver.{t:<16} {fmt(spark.table(f'{S}.{t}').count()):>7} linhas")
print(f"silver.{'cliente':<16} {fmt(linhas_cli):>7} linhas | {fmt(atuais_cli)} atuais | {lotes_cli} lotes aplicados")
display(spark.sql(f"""
    SELECT codigo_cliente, nome_cliente, cidade, versao, valido_de, valido_ate, atual, _lote
    FROM {S}.cliente
    WHERE codigo_cliente IN (SELECT codigo_cliente FROM {S}.cliente GROUP BY codigo_cliente HAVING COUNT(*) > 1)
    ORDER BY codigo_cliente, versao"""))

# COMMAND ----------

# DBTITLE 1,Bloco 4.3 - CRM: territorio, usuario_crm, setor_ocupacao e produto_crm
# Bloco 4.3 — CRM: territorio, usuario_crm, setor_ocupacao e produto_crm
# ============================================================
# Território, usuários e ocupação vêm completos em cada lote: vale o último lote
def ultimo_lote(view):
    return f"(SELECT * FROM {view} WHERE _ordem_lote = (SELECT MAX(_ordem_lote) FROM {view}))"

# ---- silver.territorio: setor -> distrito -> regional ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.territorio AS
WITH t AS {ultimo_lote('stg_veeva_territory2')}
SELECT t.id_territorio, t.codigo_territorio, t.nome_territorio, t.tipo_territorio, t.id_territorio_pai,
       CASE WHEN t.tipo_territorio = 'Distrito' THEN t.codigo_territorio
            WHEN p.tipo_territorio = 'Distrito' THEN p.codigo_territorio END  AS codigo_distrito,
       CASE WHEN t.tipo_territorio = 'Distrito' THEN t.nome_territorio
            WHEN p.tipo_territorio = 'Distrito' THEN p.nome_territorio END    AS nome_distrito,
       CASE WHEN t.tipo_territorio = 'Regional' THEN t.codigo_territorio
            WHEN p.tipo_territorio = 'Regional' THEN p.codigo_territorio
            WHEN g.tipo_territorio = 'Regional' THEN g.codigo_territorio END  AS codigo_regional,
       CASE WHEN t.tipo_territorio = 'Regional' THEN t.nome_territorio
            WHEN p.tipo_territorio = 'Regional' THEN p.nome_territorio
            WHEN g.tipo_territorio = 'Regional' THEN g.nome_territorio END    AS nome_regional,
       t._arquivo, t._lote
FROM t
LEFT JOIN t p ON p.id_territorio = t.id_territorio_pai
LEFT JOIN t g ON g.id_territorio = p.id_territorio_pai""")

# ---- silver.usuario_crm (User: EmployeeNumber = Employee_ID do Workday) ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.usuario_crm AS
SELECT id_usuario, login, nome, id_colaborador, cargo,
       try_cast(ativo AS BOOLEAN)                      AS ativo,
       to_date(try_cast(data_criacao AS TIMESTAMP))    AS data_criacao,
       to_date(try_cast(data_alteracao AS TIMESTAMP))  AS data_alteracao,
       _arquivo, _lote
FROM {ultimo_lote('stg_veeva_user')} u""")

# ---- silver.setor_ocupacao: quem ocupou cada território e quando ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.setor_ocupacao AS
SELECT a.id AS id_ocupacao, a.id_usuario, u.id_colaborador, u.nome AS nome_usuario,
       a.id_territorio, t.codigo_territorio, t.tipo_territorio, t.codigo_distrito, t.codigo_regional,
       a.papel,
       try_cast(a.inicio AS DATE) AS inicio,
       try_cast(a.fim AS DATE)    AS fim,
       a._arquivo, a._lote
FROM {ultimo_lote('stg_veeva_user_territory2_association')} a
LEFT JOIN {S}.usuario_crm u ON u.id_usuario = a.id_usuario
LEFT JOIN {S}.territorio t  ON t.id_territorio = a.id_territorio""")

# ---- silver.produto_crm (Product_vod: detalhe e amostra; External_ID = MATNR) ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.produto_crm AS
SELECT id_produto_crm, nome_produto, tipo_produto, codigo_produto, classe_terapeutica,
       try_cast(produto_proprio AS BOOLEAN) AS produto_proprio,
       _arquivo, _lote
FROM {ultimo_lote('stg_veeva_product')} p""")

for t in ["territorio", "usuario_crm", "setor_ocupacao", "produto_crm"]:
    print(f"silver.{t:<16} {fmt(spark.table(f'{S}.{t}').count()):>7} linhas")
display(spark.sql(f"""
    SELECT tipo_territorio, COUNT(*) AS territorios,
           SUM(CASE WHEN codigo_regional IS NULL THEN 1 ELSE 0 END) AS sem_regional,
           SUM(CASE WHEN tipo_territorio IN ('Visitação médica', 'Trade') AND codigo_distrito IS NULL THEN 1 ELSE 0 END) AS setor_sem_distrito
    FROM {S}.territorio GROUP BY tipo_territorio ORDER BY territorios DESC"""))

# COMMAND ----------

# DBTITLE 1,Bloco 4.4 - CRM: farmacia e medico (SCD2) e de_para_medico (I5)
# Bloco 4.4 — CRM: farmacia e medico (SCD2) e de_para_medico (I5)
# ============================================================
# Endereço principal e setor de cada conta (vêm só na carga inicial: vale o último lote de cada conta)
spark.sql("""
CREATE OR REPLACE TEMP VIEW src_endereco AS
SELECT id_conta, cidade, uf, cep, regiao_auditoria
FROM stg_veeva_address
WHERE try_cast(principal AS BOOLEAN)
QUALIFY row_number() OVER (PARTITION BY id_conta ORDER BY _ordem_lote DESC) = 1""")
spark.sql("""
CREATE OR REPLACE TEMP VIEW src_setor AS
SELECT id_conta, trim(BOTH ';' FROM setores) AS codigo_setor
FROM stg_veeva_account_territory_loader
QUALIFY row_number() OVER (PARTITION BY id_conta ORDER BY _ordem_lote DESC) = 1""")

# Contas do Veeva tipadas, com endereço e setor (uma linha por conta e por lote em que ela veio)
spark.sql("""
CREATE OR REPLACE TEMP VIEW src_conta AS
SELECT a.id_conta, a.tipo_conta, a.nome, a.primeiro_nome, a.sobrenome, a.especialidade, a.registro,
       a.numero_crm, a.uf_crm, try_cast(a.decil_potencial AS INT) AS decil_potencial,
       a.cnpj, a.tipo_pdv, a.rede_ou_associacao, a.cluster_pdv, a.fornecedor_principal, a.id_externo,
       e.cidade, e.uf, e.cep, e.regiao_auditoria, s.codigo_setor,
       to_date(try_cast(a.data_criacao AS TIMESTAMP))   AS data_criacao,
       to_date(try_cast(a.data_alteracao AS TIMESTAMP)) AS data_alteracao,
       a._arquivo, a._lote, a._ordem_lote
FROM stg_veeva_account a
LEFT JOIN src_endereco e ON e.id_conta = a.id_conta
LEFT JOIN src_setor s    ON s.id_conta = a.id_conta""")
spark.sql("CREATE OR REPLACE TEMP VIEW src_farmacia AS SELECT * FROM src_conta WHERE tipo_conta = 'Pharmacy_vod'")
spark.sql("CREATE OR REPLACE TEMP VIEW src_medico AS SELECT * FROM src_conta WHERE tipo_conta = 'Professional_vod'")

attr_farmacia = ["nome", "cnpj", "tipo_pdv", "rede_ou_associacao", "cluster_pdv", "fornecedor_principal", "decil_potencial",
                 "id_externo", "cidade", "uf", "cep", "regiao_auditoria", "codigo_setor"]
attr_medico   = ["nome", "primeiro_nome", "sobrenome", "especialidade", "registro", "numero_crm", "uf_crm", "decil_potencial",
                 "id_externo", "cidade", "uf", "cep", "regiao_auditoria", "codigo_setor"]
linhas_far, atuais_far, lotes_far = scd2(f"{S}.farmacia", "src_farmacia", "id_conta", attr_farmacia,
                                         ["id_conta"] + attr_farmacia + ["data_criacao", "data_alteracao"])
linhas_med, atuais_med, lotes_med = scd2(f"{S}.medico", "src_medico", "id_conta", attr_medico,
                                         ["id_conta"] + attr_medico + ["data_criacao", "data_alteracao"])

# ---- silver.de_para_medico (I5): mesmo CRM + UF = mesmo médico; o principal é o que tem id externo ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.de_para_medico AS
WITH m AS (
    SELECT id_conta, nome, numero_crm, uf_crm, id_externo, data_criacao
    FROM {S}.medico WHERE atual
), r AS (
    SELECT m.*,
           CASE WHEN numero_crm IS NULL THEN id_conta
                ELSE first_value(id_conta) OVER (PARTITION BY numero_crm, uf_crm
                                                 ORDER BY CASE WHEN id_externo IS NULL THEN 1 ELSE 0 END, data_criacao, id_conta)
           END AS id_conta_principal,
           CASE WHEN numero_crm IS NULL THEN 1
                ELSE COUNT(*) OVER (PARTITION BY numero_crm, uf_crm) END AS contas_mesmo_crm
    FROM m
)
SELECT id_conta, nome, numero_crm, uf_crm, id_externo, id_conta_principal,
       id_conta <> id_conta_principal AS duplicada, contas_mesmo_crm
FROM r""")

print(f"silver.{'farmacia':<16} {fmt(linhas_far):>7} linhas | {fmt(atuais_far)} atuais | {lotes_far} lote(s) aplicado(s)")
print(f"silver.{'medico':<16} {fmt(linhas_med):>7} linhas | {fmt(atuais_med)} atuais | {lotes_med} lote(s) aplicado(s)")
dup = spark.sql(f"SELECT COUNT(*) AS n FROM {S}.de_para_medico WHERE duplicada").collect()[0]["n"]
print(f"silver.{'de_para_medico':<16} {fmt(spark.table(f'{S}.de_para_medico').count()):>7} linhas | contas duplicadas ligadas ao principal: {dup}")
display(spark.sql(f"""
    SELECT versao, COUNT(*) AS versoes_de_medico, MIN(valido_de) AS primeira_data, MAX(valido_de) AS ultima_data
    FROM {S}.medico GROUP BY versao ORDER BY versao"""))
display(spark.sql(f"""
    SELECT d.numero_crm, d.uf_crm, d.id_conta AS conta_duplicada, d.nome AS nome_duplicada,
           d.id_conta_principal, p.nome AS nome_principal, p.id_externo AS id_externo_principal
    FROM {S}.de_para_medico d JOIN {S}.de_para_medico p ON p.id_conta = d.id_conta_principal
    WHERE d.duplicada ORDER BY d.uf_crm, d.numero_crm LIMIT 10"""))

# COMMAND ----------

# DBTITLE 1,Bloco 4.5 - Workday: colaborador e colaborador_movimentacao
# Bloco 4.5 — Workday: colaborador e colaborador_movimentacao
# ============================================================
# Worker report vem completo em cada lote: vale o último (data de corte mais recente)
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.colaborador AS
SELECT id_colaborador, nome, empresa, local, organizacao, id_gestor, id_posicao, centro_custo,
       familia_cargo, cargo, nivel, tipo_vinculo, jornada, genero,
       try_cast(data_admissao AS DATE)     AS data_admissao,
       try_cast(data_desligamento AS DATE) AS data_desligamento,
       tipo_desligamento, motivo_desligamento,
       try_cast(data_desligamento AS DATE) IS NULL AS ativo,
       _arquivo, _lote
FROM {ultimo_lote('stg_workday_worker_report')} w""")

# Movimentações chegam por lote (o que aconteceu no período): junta todos os lotes, sem repetir
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.colaborador_movimentacao AS
SELECT id_colaborador, tipo_movimentacao,
       try_cast(data_efetiva AS DATE) AS data_efetiva,
       cargo_anterior, cargo_novo, posicao_anterior, posicao_nova, organizacao_anterior, organizacao_nova,
       MIN(_arquivo) AS _arquivo, MIN(_lote) AS _lote
FROM stg_workday_job_change_events
GROUP BY ALL""")

for t in ["colaborador", "colaborador_movimentacao"]:
    print(f"silver.{t:<25} {fmt(spark.table(f'{S}.{t}').count()):>7} linhas")
display(spark.sql(f"""
    SELECT ativo, COUNT(*) AS colaboradores, MIN(data_admissao) AS primeira_admissao, MAX(data_desligamento) AS ultimo_desligamento
    FROM {S}.colaborador GROUP BY ativo"""))
display(spark.sql(f"""
    SELECT tipo_movimentacao, COUNT(*) AS movimentacoes, MIN(data_efetiva) AS primeira, MAX(data_efetiva) AS ultima
    FROM {S}.colaborador_movimentacao GROUP BY tipo_movimentacao"""))

# COMMAND ----------

# DBTITLE 1,Bloco 4.6 - De-para de EAN e pendências de cadastro (I4, I5 e I6)
# Bloco 4.6 — De-para de EAN e pendências de cadastro (I4, I5 e I6)
# ============================================================
# ---- Função de validação do CNPJ (dígitos verificadores), reutilizada no Lab 5 ----
def soma(pesos):
    return " + ".join(f"try_cast(substr(cnpj, {i + 1}, 1) AS INT) * {p}" for i, p in enumerate(pesos))
P1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
P2 = [6] + P1
spark.sql(f"""
CREATE OR REPLACE FUNCTION {CATALOGO}.meta.cnpj_valido(cnpj STRING)
RETURNS BOOLEAN
COMMENT 'TRUE se o CNPJ tem 14 dígitos, não é uma sequência repetida e os dois dígitos verificadores conferem (Lab 4)'
RETURN CASE
    WHEN cnpj IS NULL OR cnpj NOT RLIKE '^[0-9]{{14}}$' THEN false
    WHEN length(replace(cnpj, substr(cnpj, 1, 1), '')) = 0 THEN false
    ELSE try_cast(substr(cnpj, 13, 1) AS INT) = CASE WHEN ({soma(P1)}) % 11 < 2 THEN 0 ELSE 11 - ({soma(P1)}) % 11 END
     AND try_cast(substr(cnpj, 14, 1) AS INT) = CASE WHEN ({soma(P2)}) % 11 < 2 THEN 0 ELSE 11 - ({soma(P2)}) % 11 END
END""")

# ---- silver.de_para_ean: EAN do SAP + código do produto nos distribuidores L4 ----
spark.sql(f"""
CREATE OR REPLACE TABLE {S}.de_para_ean AS
SELECT 'SAP' AS origem, CAST(NULL AS STRING) AS codigo_parceiro, ean AS codigo_origem, ean, codigo_produto,
       descricao_curta AS descricao_origem, true AS produto_existe, true AS ean_confere
FROM {S}.produto
UNION ALL
SELECT 'DISTRIBUIDOR', d.codigo_parceiro, d.codigo_produto_distribuidor, d.ean, d.codigo_produto, d.descricao_distribuidor,
       p.codigo_produto IS NOT NULL, coalesce(p.ean = d.ean, false)
FROM stg_regras_de_para_ean_distribuidor d
LEFT JOIN {S}.produto p ON p.codigo_produto = d.codigo_produto""")

# ---- Sell out da bronze em um formato só (só o que a pendência precisa) ----
PARCEIRO    = "regexp_extract(_arquivo, 'sellout_((DIST|REDE)[0-9]+)_', 1)"
COMPETENCIA = "regexp_extract(_arquivo, '_([0-9]{6})(_reenvio)?[.]csv$', 1)"
def qtd(c):
    return f"try_cast(replace({c}, ',', '.') AS DECIMAL(18,2))"
spark.sql(f"""
CREATE OR REPLACE TEMP VIEW sellout_cadastro AS
SELECT 'L1' AS layout, {PARCEIRO} AS parceiro, {COMPETENCIA} AS competencia, cnpj_farmacia AS cnpj, ean,
       CAST(NULL AS STRING) AS codigo_dist, {qtd('quantidade')} AS unidades, _arquivo FROM {B}.dist_sellout_l1
UNION ALL
SELECT 'L2', {PARCEIRO}, {COMPETENCIA}, CNPJ, COD_EAN, NULL, {qtd('QTD')}, _arquivo FROM {B}.dist_sellout_l2
UNION ALL
SELECT 'L3', {PARCEIRO}, {COMPETENCIA}, CNPJ_CLIENTE, EAN, NULL, {qtd('UNIDADES')}, _arquivo FROM {B}.dist_sellout_l3
UNION ALL
SELECT 'L4', x.parceiro, x.competencia, x.CNPJ, d.ean, x.COD_PRODUTO_DIST, x.unidades, x._arquivo
FROM (SELECT {PARCEIRO} AS parceiro, {COMPETENCIA} AS competencia, CNPJ, COD_PRODUTO_DIST, {qtd('QTD')} AS unidades, _arquivo
      FROM {B}.dist_sellout_l4) x
LEFT JOIN {S}.de_para_ean d ON d.origem = 'DISTRIBUIDOR' AND d.codigo_parceiro = x.parceiro AND d.codigo_origem = x.COD_PRODUTO_DIST
UNION ALL
SELECT 'L5', {PARCEIRO}, {COMPETENCIA}, CNPJ_LOJA, EAN, NULL, {qtd('QTD_VENDIDA')}, _arquivo FROM {B}.dist_sellout_l5""")

# ---- meta.cadastro_pendencias: o que não tem cadastro (marcado, não corrigido) ----
spark.sql(f"""
CREATE TABLE IF NOT EXISTS {T_PENDENCIAS} (
    id_execucao STRING, codigo_gabarito STRING, tipo STRING, chave STRING, codigo_parceiro STRING,
    primeira_competencia STRING, ultima_competencia STRING, arquivos BIGINT, linhas BIGINT, unidades BIGINT,
    detalhe STRING, data_registro TIMESTAMP)""")
spark.sql(f"DELETE FROM {T_PENDENCIAS} WHERE id_execucao = '{ID_EXECUCAO}'")      # rodar de novo não duplica
spark.sql(f"""
CREATE OR REPLACE TEMP VIEW pendencias_execucao AS
WITH s AS (
    SELECT s.*, f.cnpj IS NOT NULL AS tem_cadastro, {CATALOGO}.meta.cnpj_valido(s.cnpj) AS cnpj_ok
    FROM sellout_cadastro s
    LEFT JOIN (SELECT DISTINCT cnpj FROM {S}.farmacia WHERE atual) f ON f.cnpj = s.cnpj
), agrupa AS (
    -- I4: CNPJ válido sem farmácia no Veeva, ou CNPJ com dígito verificador inválido
    SELECT 'I4' AS codigo_gabarito,
           CASE WHEN cnpj_ok THEN 'CNPJ_SEM_CADASTRO' ELSE 'CNPJ_INVALIDO' END AS tipo,
           cnpj AS chave, parceiro, competencia, _arquivo, unidades, CAST(NULL AS STRING) AS detalhe
    FROM s WHERE NOT tem_cadastro
    UNION ALL
    -- I6: EAN que não existe no SAP
    SELECT 'I6', 'EAN_SEM_DEPARA', ean, parceiro, competencia, _arquivo, unidades, NULL
    FROM s WHERE layout <> 'L4' AND ean IS NOT NULL AND ean NOT IN (SELECT ean FROM {S}.produto)
    UNION ALL
    -- L4: código do distribuidor sem de-para para EAN
    SELECT NULL, 'CODIGO_DIST_SEM_DEPARA', codigo_dist, parceiro, competencia, _arquivo, unidades, NULL
    FROM s WHERE layout = 'L4' AND ean IS NULL
)
SELECT '{ID_EXECUCAO}', codigo_gabarito, tipo, chave, parceiro,
       MIN(competencia), MAX(competencia), COUNT(DISTINCT _arquivo), COUNT(*), CAST(SUM(unidades) AS BIGINT),
       MAX(detalhe), current_timestamp()
FROM agrupa
GROUP BY codigo_gabarito, tipo, chave, parceiro
UNION ALL
-- I5: médico duplicado (mesmo CRM + UF de outra conta)
SELECT '{ID_EXECUCAO}', 'I5', 'MEDICO_DUPLICADO', id_conta, NULL, NULL, NULL, NULL, NULL, NULL,
       concat('CRM ', numero_crm, '/', uf_crm, ' -> conta principal ', id_conta_principal), current_timestamp()
FROM {S}.de_para_medico WHERE duplicada""")
spark.sql(f"INSERT INTO {T_PENDENCIAS} SELECT * FROM pendencias_execucao")

for t in ["de_para_ean"]:
    print(f"silver.{t:<16} {fmt(spark.table(f'{S}.{t}').count()):>7} linhas")
print(f"Pendências gravadas em {T_PENDENCIAS} (execução {ID_EXECUCAO}):")
display(spark.sql(f"""
    SELECT codigo_gabarito, tipo, COUNT(*) AS chaves, COUNT(DISTINCT codigo_parceiro) AS parceiros,
           MIN(primeira_competencia) AS desde, SUM(linhas) AS linhas, SUM(unidades) AS unidades
    FROM {T_PENDENCIAS} WHERE id_execucao = '{ID_EXECUCAO}'
    GROUP BY codigo_gabarito, tipo ORDER BY codigo_gabarito, tipo"""))

# COMMAND ----------

# DBTITLE 1,Bloco 4.7 - Conferência dos cadastros e checkpoint (meta.silver_cadastros_conferencia)
# Bloco 4.7 — Conferência dos cadastros e checkpoint (meta.silver_cadastros_conferencia)
# ============================================================
def valor(sql):
    return spark.sql(sql).collect()[0][0]

checagens = []   # (grupo, checagem, esperado, encontrado)
def checa(grupo, nome, esperado, encontrado):
    checagens.append((grupo, nome, str(esperado), str(encontrado)))

# 1) Cadastros em SCD2: uma versão atual por chave, todas as chaves da bronze, vigências sem sobreposição
for tabela, chave, origem in [("cliente", "codigo_cliente", "stg_sap_cliente"),
                              ("farmacia", "id_conta", "stg_veeva_account WHERE tipo_conta = 'Pharmacy_vod'"),
                              ("medico", "id_conta", "stg_veeva_account WHERE tipo_conta = 'Professional_vod'")]:
    chaves_bronze = valor(f"SELECT COUNT(DISTINCT {chave}) FROM {origem}")
    checa("SCD2", f"{tabela}: chaves atuais = chaves na bronze", chaves_bronze,
          valor(f"SELECT COUNT(*) FROM {S}.{tabela} WHERE atual"))
    checa("SCD2", f"{tabela}: chaves com mais de 1 versão atual", 0,
          valor(f"SELECT COUNT(*) FROM (SELECT {chave} FROM {S}.{tabela} WHERE atual GROUP BY {chave} HAVING COUNT(*) > 1)"))
    checa("SCD2", f"{tabela}: vigências sobrepostas ou invertidas", 0,
          valor(f"""SELECT COUNT(*) FROM (
                        SELECT valido_de, valido_ate, LEAD(valido_de) OVER (PARTITION BY {chave} ORDER BY versao) AS prox
                        FROM {S}.{tabela})
                    WHERE valido_ate < valido_de OR (prox IS NOT NULL AND prox <> valido_ate)"""))

# 2) Cadastros de foto (último lote) e de lote único: linhas = linhas do lote na bronze
for tabela, origem in [("produto", "stg_sap_material"), ("produto_preco", "stg_sap_condicoes_preco"),
                       ("territorio", "stg_veeva_territory2"), ("usuario_crm", "stg_veeva_user"),
                       ("setor_ocupacao", "stg_veeva_user_territory2_association"), ("produto_crm", "stg_veeva_product"),
                       ("colaborador", "stg_workday_worker_report")]:
    checa("Linhas", f"{tabela}: linhas = último lote da bronze",
          valor(f"SELECT COUNT(*) FROM {origem} WHERE _ordem_lote = (SELECT MAX(_ordem_lote) FROM {origem})"),
          valor(f"SELECT COUNT(*) FROM {S}.{tabela}"))
checa("Linhas", "colaborador_movimentacao: movimentações distintas de todos os lotes",
      valor("SELECT COUNT(*) FROM (SELECT DISTINCT * EXCEPT (_arquivo, _lote, _ordem_lote) FROM stg_workday_job_change_events)"),
      valor(f"SELECT COUNT(*) FROM {S}.colaborador_movimentacao"))

# 3) Integridade entre cadastros
checa("Integridade", "produto: EAN repetido", 0,
      valor(f"SELECT COUNT(*) FROM (SELECT ean FROM {S}.produto GROUP BY ean HAVING COUNT(*) > 1)"))
checa("Integridade", "de_para_ean: código de distribuidor sem produto ou com EAN diferente do SAP", 0,
      valor(f"SELECT COUNT(*) FROM {S}.de_para_ean WHERE NOT produto_existe OR NOT ean_confere"))
checa("Integridade", "territorio: setor de visitação/trade sem distrito ou território sem regional", 0,
      valor(f"""SELECT COUNT(*) FROM {S}.territorio
                WHERE codigo_regional IS NULL
                   OR (tipo_territorio IN ('Visitação médica', 'Trade') AND codigo_distrito IS NULL)"""))
checa("Integridade", "farmácias e médicos atuais sem setor ou sem endereço", 0,
      valor(f"""SELECT COUNT(*) FROM (SELECT codigo_setor, cidade FROM {S}.farmacia WHERE atual
                                    UNION ALL SELECT codigo_setor, cidade FROM {S}.medico WHERE atual)
                WHERE codigo_setor IS NULL OR cidade IS NULL"""))
checa("Integridade", "setor_ocupacao: usuário ou território sem cadastro", 0,
      valor(f"SELECT COUNT(*) FROM {S}.setor_ocupacao WHERE id_colaborador IS NULL OR codigo_territorio IS NULL"))
checa("Integridade", "usuario_crm: colaborador sem cadastro no Workday", 0,
      valor(f"""SELECT COUNT(*) FROM {S}.usuario_crm u LEFT JOIN {S}.colaborador c ON c.id_colaborador = u.id_colaborador
                WHERE c.id_colaborador IS NULL"""))
checa("Integridade", "pendência L4: código de distribuidor sem de-para", 0,
      valor(f"SELECT COUNT(*) FROM {T_PENDENCIAS} WHERE id_execucao = '{ID_EXECUCAO}' AND tipo = 'CODIGO_DIST_SEM_DEPARA'"))

# 4) Gabarito (gabarito/problemas_plantados.csv)
def pend(sql_where, expr="COUNT(DISTINCT chave)"):
    return valor(f"SELECT {expr} FROM {T_PENDENCIAS} WHERE id_execucao = '{ID_EXECUCAO}' AND {sql_where}")
checa("Gabarito", "I4: CNPJs válidos sem cadastro", 40, pend("tipo = 'CNPJ_SEM_CADASTRO'"))
sem_cad_07 = pend("tipo = 'CNPJ_SEM_CADASTRO' AND codigo_parceiro = 'DIST07'")
sem_cad_11 = pend("tipo = 'CNPJ_SEM_CADASTRO' AND codigo_parceiro = 'DIST11'")
checa("Gabarito", "I4: ... no DIST07 / no DIST11", "20 / 20", f"{sem_cad_07} / {sem_cad_11}")
checa("Gabarito", "I4: CNPJs com dígito verificador inválido (DIST11)", 15, pend("tipo = 'CNPJ_INVALIDO' AND codigo_parceiro = 'DIST11'"))
desde_sem_cad = pend("tipo = 'CNPJ_SEM_CADASTRO'", "MIN(primeira_competencia)")
desde_invalido = pend("tipo = 'CNPJ_INVALIDO'", "MIN(primeira_competencia)")
checa("Gabarito", "I4: desde (sem cadastro / inválido)", "202506 / 202508", f"{desde_sem_cad} / {desde_invalido}")
checa("Gabarito", "I5: médicos duplicados (mesmo CRM + UF)", 25, pend("tipo = 'MEDICO_DUPLICADO'"))
checa("Gabarito", "I5: duplicadas com id externo vazio", 25,
      valor(f"SELECT COUNT(*) FROM {S}.de_para_medico WHERE duplicada AND id_externo IS NULL"))
eans_i6 = pend("tipo = 'EAN_SEM_DEPARA'")
parceiros_i6 = pend("tipo = 'EAN_SEM_DEPARA'", "concat_ws(',', array_sort(collect_set(codigo_parceiro)))")
checa("Gabarito", "I6: EANs sem de-para (parceiro)", "3 / DIST18", f"{eans_i6} / {parceiros_i6}")
checa("Gabarito", "I6: caixas sem produto", 139264, pend("tipo = 'EAN_SEM_DEPARA'", "SUM(unidades)"))

# Grava a conferência (histórico por id_execucao, idempotente)
schema_c = T.StructType([T.StructField(n, T.StringType()) for n in ["id_execucao", "grupo", "checagem", "esperado", "encontrado", "status"]])
linhas_c = [(ID_EXECUCAO, g, n, e, f, "OK" if e == f else "NOK") for g, n, e, f in checagens]
if spark.catalog.tableExists(T_CONFERENCIA):
    spark.sql(f"DELETE FROM {T_CONFERENCIA} WHERE id_execucao = '{ID_EXECUCAO}'")
(spark.createDataFrame(linhas_c, schema_c)
     .withColumn("data_conferencia", F.current_timestamp())
     .write.mode("append").saveAsTable(T_CONFERENCIA))

display(spark.sql(f"""SELECT grupo, checagem, esperado, encontrado, status FROM {T_CONFERENCIA}
                      WHERE id_execucao = '{ID_EXECUCAO}'"""))
nok = [l for l in linhas_c if l[5] != "OK"]
print(f"Checagens: {len(linhas_c)} | OK: {len(linhas_c) - len(nok)} | NOK: {len(nok)}")
for l in nok:
    print(f"  - NOK  {l[1]} | {l[2]}: esperado {l[3]}, encontrado {l[4]}")
if nok:
    raise RuntimeError(f"CHECKPOINT NOK na execução {ID_EXECUCAO}: veja as checagens acima.")
print(f"CHECKPOINT OK · execução {ID_EXECUCAO}")
