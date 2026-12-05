# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 05 · Silver de fatos (ZanonPharma)
# MAGIC Os fatos da bronze (SAP, BPC, distribuidores, auditorias, Veeva, Workday e relatórios) são levados à **silver** pelo pipeline declarativo **`lab05_silver_fatos`** (Lakeflow), com nomes de negócio, tipos corretos, sinais do SAP e **expectations** que marcam os problemas sem apagar nenhuma linha. Este notebook confere o antes e o depois do pipeline.
# MAGIC Rode uma célula por vez e mande o print do resultado de cada bloco.
# MAGIC
# MAGIC | Bloco | Pergunta |
# MAGIC |---|---|
# MAGIC | 5.1 | A bronze (Lab 3) e os cadastros (Lab 4) estão prontos e o dicionário traduz todas as colunas dos fatos? Se não, a execução **para aqui**. |
# MAGIC | 5.2 | *(fora deste notebook)* O pipeline `lab05_silver_fatos` rodou e criou as 30 tabelas silver e o `meta.dq_regra`? |
# MAGIC | 5.3 | Nenhuma linha se perdeu ou se repetiu da bronze para a silver? |
# MAGIC | 5.4 | Quantas linhas violam cada regra? O resultado (e a ressalva do DIST12) vai para `meta.dq_resultado` e bate com o log de eventos do pipeline? |
# MAGIC | 5.5 | Sinais, conversões e problemas plantados batem com o gabarito? A célula falha se o checkpoint for NOK. |
# MAGIC
# MAGIC Linguagem: Python + SQL · Compute: Serverless · Tabelas sempre com o nome completo `zanonpharma.`

# COMMAND ----------

# DBTITLE 1,Bloco 5.1 - Pré-requisito (bronze, cadastros do Lab 4 e dicionário)
# Bloco 5.1 — Pré-requisito (bronze, cadastros do Lab 4 e dicionário)
# ============================================================
import re, uuid
from datetime import datetime, timezone, timedelta
from pyspark.sql import types as T, functions as F

# Parâmetros (no Lab 33 viram parâmetros do Job)
CATALOGO       = "zanonpharma"
B, S, M        = "zanonpharma.bronze", "zanonpharma.silver", "zanonpharma.meta"
T_BRONZE_CONF  = f"{M}.bronze_conferencia"
T_CAD_CONF     = f"{M}.silver_cadastros_conferencia"
T_DQ_REGRA     = f"{M}.dq_regra"
T_DQ_RESULTADO = f"{M}.dq_resultado"
T_CONFERENCIA  = f"{M}.silver_fatos_conferencia"
T_QUARENTENA   = f"{B}.quarentena_layout"
LINHAGEM = {"_arquivo", "_lote", "_dt_carga", "_id_execucao", "_rescued_data"}
ORDEM_LOTE = "CASE WHEN _lote = 'carga_inicial' THEN '0000-00' ELSE substring(_lote, 7) END"

ID_EXECUCAO = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
print("id_execucao:", ID_EXECUCAO)

def fmt(n):
    """Número no padrão brasileiro (1.234.567)."""
    return f"{n:,}".replace(",", ".")

def valor(sql):
    return spark.sql(sql).collect()[0][0]

def nome_bronze(coluna):
    return re.sub(r"[ ,;{}()\n\t=]+", "_", coluna).strip("_")

# Silver de fatos -> (tabelas bronze de origem, carga). "foto" = arquivo completo em cada lote: vale o último lote.
SILVER = {
    "conta_contabil":          (["sap_plano_contas"], "foto"),
    "centro_custo":            (["sap_centro_custo"], "foto"),
    "acordo_comercial":        (["sap_acordos_rebate"], "foto"),
    "custo_padrao":            (["sap_custo_padrao"], "foto"),
    "mix_minimo":              (["regras_mix_minimo"], "foto"),
    "concorrente":             (["regras_concorrentes"], "foto"),
    "faturamento":             (["sap_faturamento"], "movimento"),
    "pedido":                  (["sap_pedidos"], "movimento"),
    "lancamento_contabil":     (["sap_acdoca"], "movimento"),
    "meta_vendas":             (["bpc_meta_vendas"], "movimento"),
    "orcamento":               (["bpc_orcamento"], "movimento"),
    "recebimento_arquivo":     (["dist_log_recebimento_sftp"], "movimento"),
    "sellout":                 ([f"dist_sellout_l{i}" for i in range(1, 6)], "movimento"),
    "estoque":                 ([f"dist_estoque_l{i}" for i in range(1, 5)], "movimento"),
    "auditoria_dispensacao":   (["auditoria_dispensacao"], "movimento"),
    "auditoria_prescricao":    (["auditoria_prescricao"], "movimento"),
    "crm_visita":              (["veeva_call2"], "movimento"),
    "crm_amostra":             (["veeva_call2_sample"], "movimento"),
    "crm_consentimento":       (["veeva_multichannel_consent"], "movimento"),
    "crm_campanha":            (["veeva_campaign"], "foto"),
    "crm_campanha_publico":    (["veeva_campaign_target"], "movimento"),
    "crm_campanha_atividade":  (["veeva_multichannel_activity_line"], "movimento"),
    "crm_evento":              (["veeva_medical_event"], "movimento"),
    "crm_evento_participante": (["veeva_event_attendee"], "movimento"),
    "people_avaliacao":        (["workday_performance_review"], "movimento"),
    "people_vaga":             (["workday_job_requisitions"], "foto"),
    "people_pesquisa_pergunta": (["workday_engagement_survey_questions"], "foto"),
    "people_pesquisa_resposta": (["workday_engagement_survey"], "movimento"),
    "relatorio_comercial":     (["relatorio_comercial"], "movimento"),
    "relatorio_headcount":     (["relatorio_headcount_reportado"], "movimento"),
}
BRONZE = [t for origem, _ in SILVER.values() for t in origem]

# Família de cada tabela bronze no dicionário (a mesma do pipeline)
def familia(tabela):
    m = re.fullmatch(r"dist_sellout_l(\d)", tabela)
    if m:
        return ("sellout", f"(layout L{m.group(1)}:")
    if tabela.startswith("dist_estoque_"):
        return "estoque_<COD>_*.csv"
    return {"sap_plano_contas": "sap_plano_contas.csv", "sap_centro_custo": "sap_centro_custo.csv",
            "sap_acordos_rebate": "sap_acordos_rebate.csv", "sap_custo_padrao": "sap_custo_padrao.csv",
            "regras_mix_minimo": "mix_minimo.csv", "regras_concorrentes": "concorrentes.csv",
            "sap_faturamento": "sap_faturamento_*.csv", "sap_pedidos": "sap_pedidos_*.csv", "sap_acdoca": "sap_acdoca_*.csv",
            "bpc_meta_vendas": "bpc_meta_vendas_*.csv", "bpc_orcamento": "bpc_orcamento_*.csv",
            "dist_log_recebimento_sftp": "log_recebimento_sftp.csv",
            "auditoria_dispensacao": "auditoria_dispensacao_*.csv", "auditoria_prescricao": "auditoria_prescricao_*.csv",
            "veeva_call2": "veeva_call2_vod__c_*.csv", "veeva_call2_sample": "veeva_call2_sample_vod__c_*.csv",
            "veeva_multichannel_consent": "veeva_multichannel_consent_vod__c.csv", "veeva_campaign": "veeva_campaign_vod__c.csv",
            "veeva_campaign_target": "veeva_campaign_target_vod__c.csv",
            "veeva_multichannel_activity_line": "veeva_multichannel_activity_line_vod__c_*.csv",
            "veeva_medical_event": "veeva_medical_event_vod__c.csv", "veeva_event_attendee": "veeva_event_attendee_vod__c.csv",
            "workday_performance_review": "workday_performance_review_*.csv", "workday_job_requisitions": "workday_job_requisitions.csv",
            "workday_engagement_survey": "workday_engagement_survey_2026.csv",
            "workday_engagement_survey_questions": "workday_engagement_survey_questions.csv",
            "relatorio_comercial": "relatorio_comercial_*.csv", "relatorio_headcount_reportado": "headcount_reportado_*.csv"}[tabela]

problemas = []

# ---- 1) Bronze conferida (Lab 3) ----
u = spark.sql(f"""
    SELECT id_execucao, COUNT(*) AS arquivos, SUM(CASE WHEN status IN ('OK', 'QUARENTENA') THEN 1 ELSE 0 END) AS ok_ou_quarentena
    FROM {T_BRONZE_CONF} GROUP BY id_execucao ORDER BY MAX(data_conferencia) DESC LIMIT 1""").collect()
if not u:
    problemas.append(f"PRÉ-REQUISITO: {T_BRONZE_CONF} vazia (rode o Lab 3)")
else:
    u = u[0]
    print(f"Bronze {u['id_execucao']} | {fmt(u['arquivos'])} arquivos | OK ou quarentena: {fmt(u['ok_ou_quarentena'])}")
    if u["arquivos"] != u["ok_ou_quarentena"]:
        problemas.append(f"PRÉ-REQUISITO: a conferência da bronze {u['id_execucao']} tem arquivo fora de OK/QUARENTENA")

# ---- 2) Checkpoint do Lab 4 todo OK ----
c = spark.sql(f"""
    SELECT id_execucao, COUNT(*) AS checagens, SUM(CASE WHEN status = 'OK' THEN 1 ELSE 0 END) AS ok
    FROM {T_CAD_CONF} GROUP BY id_execucao ORDER BY MAX(data_conferencia) DESC LIMIT 1""").collect()
if not c:
    problemas.append(f"PRÉ-REQUISITO: {T_CAD_CONF} vazia (rode o Lab 4)")
else:
    c = c[0]
    print(f"Lab 4: {c['ok']} de {c['checagens']} OK (execução {c['id_execucao']})")
    if c["ok"] != c["checagens"]:
        problemas.append(f"PRÉ-REQUISITO: o checkpoint do Lab 4 ({c['id_execucao']}) tem checagem NOK")

# ---- 3) Tabelas de entrada ----
faltam_bronze = [t for t in BRONZE if not spark.catalog.tableExists(f"{B}.{t}")]
print(f"Tabelas bronze: {len(BRONZE) - len(faltam_bronze)} de {len(BRONZE)}")
problemas += [f"BRONZE AUSENTE: {B}.{t}" for t in faltam_bronze]
ENTRADAS = [f"{S}.{t}" for t in ["produto", "cliente", "farmacia", "medico", "de_para_medico", "territorio",
                                  "usuario_crm", "produto_crm", "colaborador", "de_para_ean"]] + \
           [f"{M}.dicionario_origem", f"{M}.landing_conferencia", T_QUARENTENA]
faltam_ent = [t for t in ENTRADAS if not spark.catalog.tableExists(t)]
print(f"Cadastros e controles (Labs 2 a 4): {len(ENTRADAS) - len(faltam_ent)} de {len(ENTRADAS)}")
problemas += [f"TABELA AUSENTE: {t}" for t in faltam_ent]

# ---- 4) Dicionário cobre todas as colunas dos fatos ----
dic = spark.table(f"{M}.dicionario_origem").select("arquivo", "campo").collect()
sem_traducao = 0
for t in BRONZE:
    if t in faltam_bronze:
        continue
    f_ = familia(t)
    if isinstance(f_, tuple):
        arqs = {r["arquivo"] for r in dic if r["arquivo"].startswith(f_[0]) and f_[1] in r["arquivo"]}
    else:
        arqs = {f_}
    campos = {nome_bronze(r["campo"]) for r in dic if r["arquivo"] in arqs}
    falta = [col for col in spark.table(f"{B}.{t}").columns if col not in LINHAGEM and col not in campos]
    if len(arqs) != 1 or falta:
        sem_traducao += len(falta) or 1
        problemas.append(f"SEM TRADUÇÃO: {t} -> {falta or 'família ausente no dicionário'}")
print(f"Colunas sem tradução: {sem_traducao}")

print(f"Problemas encontrados: {len(problemas)}")
for p in problemas:
    print("  -", p)
if problemas:
    raise RuntimeError(f"PRÉ-REQUISITO NOK: {len(problemas)} problema(s). Não rode o pipeline antes de corrigir.")
print("PRÉ-REQUISITO OK")

# COMMAND ----------

# DBTITLE 1,Bloco 5.3 - Conferência de linhas (bronze x silver)
# Bloco 5.3 — Conferência de linhas (bronze x silver), depois do pipeline (Bloco 5.2)
# ============================================================
checagens = []   # (grupo, checagem, esperado, encontrado)
def checa(grupo, nome, esperado, encontrado):
    checagens.append((grupo, nome, str(esperado), str(encontrado)))

faltam = [t for t in list(SILVER) if not spark.catalog.tableExists(f"{S}.{t}")]
faltam += [T_DQ_REGRA] if not spark.catalog.tableExists(T_DQ_REGRA) else []
if faltam:
    raise RuntimeError(f"PIPELINE INCOMPLETO: faltam {faltam}. Confira a execução do pipeline (Bloco 5.2).")

linhas = []
for tabela, (origem, carga) in SILVER.items():
    if carga == "foto":
        b = origem[0]
        esperado = valor(f"""SELECT COUNT(*) FROM {B}.{b}
                              WHERE {ORDEM_LOTE} = (SELECT MAX({ORDEM_LOTE}) FROM {B}.{b})""")
    else:
        esperado = sum(valor(f"SELECT COUNT(*) FROM {B}.{b}") for b in origem)
    encontrado = valor(f"SELECT COUNT(*) FROM {S}.{tabela}")
    linhas.append((tabela, carga, len(origem), esperado, encontrado, encontrado - esperado))
    checa("Linhas", f"{tabela}: linhas = bronze ({carga})", fmt(esperado), fmt(encontrado))

display(spark.createDataFrame(linhas, "tabela STRING, carga STRING, tabelas_bronze INT, bronze BIGINT, silver BIGINT, diferenca BIGINT"))
dif = [l for l in linhas if l[5] != 0]
print(f"Tabelas silver: {len(linhas)} | bronze: {fmt(sum(l[3] for l in linhas))} linhas | silver: {fmt(sum(l[4] for l in linhas))} linhas | com diferença: {len(dif)}")
print("LINHAS OK" if not dif else f"LINHAS NOK: {[l[0] for l in dif]}")

# COMMAND ----------

# DBTITLE 1,Bloco 5.4 - Qualidade: meta.dq_resultado e log de eventos do pipeline
# Bloco 5.4 — Qualidade: meta.dq_resultado (regras + ressalva do DIST12) e log de eventos do pipeline
# ============================================================
regras = spark.table(T_DQ_REGRA).collect()

# ---- 1) Linhas avaliadas e violadas por regra (a regra violada está em dq_regras de cada linha) ----
resultado = []
for tabela in sorted({r["tabela"] for r in regras}):
    total = valor(f"SELECT COUNT(*) FROM {S}.{tabela}")
    violadas = {x["regra"]: x["n"] for x in spark.sql(f"""
        SELECT regra, COUNT(*) AS n FROM (SELECT explode(dq_regras) AS regra FROM {S}.{tabela}) GROUP BY regra""").collect()}
    for r in [r for r in regras if r["tabela"] == tabela]:
        v = violadas.get(r["regra"], 0)
        resultado.append(("REGRA", tabela, r["regra"], r["descricao"], r["codigo_gabarito"], total, v,
                          round(100.0 * v / total, 4) if total else None, r["expressao"]))

# ---- 2) Ressalva do I2: arquivos do DIST12 na quarentena (decisão de 01/12/2026, opção A, até o Lab 15) ----
destino_q = {"dist_sellout_l1": "sellout", "dist_estoque_l1": "estoque"}
quar = spark.sql(f"""
    SELECT tabela_prevista, COUNT(*) AS arquivos, SUM(linhas_manifesto) AS linhas,
           MIN(regexp_extract(arquivo, '_([0-9]{{6}})[.]csv$', 1)) AS de, MAX(regexp_extract(arquivo, '_([0-9]{{6}})[.]csv$', 1)) AS ate,
           concat_ws(', ', collect_set(regexp_extract(arquivo, '_((DIST|REDE)[0-9]{{2}})_', 1))) AS parceiros
    FROM {T_QUARENTENA}
    WHERE id_execucao = (SELECT id_execucao FROM {T_QUARENTENA} ORDER BY data_quarentena DESC LIMIT 1)
    GROUP BY tabela_prevista""").collect()
for q in quar:
    resultado.append(("RESSALVA", destino_q.get(q["tabela_prevista"], q["tabela_prevista"]), "arquivo_em_quarentena",
                      f"Lacuna: {q['arquivos']} arquivo(s) de {q['parceiros']} ({q['de']} a {q['ate']}) em quarentena até o Lab 15; os números do período ficam sem esse parceiro",
                      "I2", None, q["linhas"], None, f"bronze.quarentena_layout -> {q['tabela_prevista']}"))

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {T_DQ_RESULTADO} (
    id_execucao STRING, tipo STRING, tabela STRING, regra STRING, descricao STRING, codigo_gabarito STRING,
    linhas_avaliadas BIGINT, linhas_violadas BIGINT, pct_violadas DOUBLE, detalhe STRING, data_registro TIMESTAMP)""")
spark.sql(f"DELETE FROM {T_DQ_RESULTADO} WHERE id_execucao = '{ID_EXECUCAO}'")          # rodar de novo não duplica
schema_r = "tipo STRING, tabela STRING, regra STRING, descricao STRING, codigo_gabarito STRING, linhas_avaliadas BIGINT, linhas_violadas BIGINT, pct_violadas DOUBLE, detalhe STRING"
(spark.createDataFrame(resultado, schema_r)
     .select(F.lit(ID_EXECUCAO).alias("id_execucao"), "*", F.current_timestamp().alias("data_registro"))
     .write.mode("append").saveAsTable(T_DQ_RESULTADO))

print(f"meta.dq_resultado · execução {ID_EXECUCAO}: {len(regras)} regras em {len({r['tabela'] for r in regras})} tabelas + {len(quar)} ressalva(s)")
display(spark.sql(f"""
    SELECT tipo, tabela, regra, codigo_gabarito, linhas_avaliadas, linhas_violadas, pct_violadas, descricao
    FROM {T_DQ_RESULTADO} WHERE id_execucao = '{ID_EXECUCAO}' AND (linhas_violadas > 0 OR tipo = 'RESSALVA')
    ORDER BY tipo DESC, codigo_gabarito, tabela, regra"""))

# ---- 3) Métricas das expectations no log de eventos do pipeline (última atualização) ----
ESQ_EXP = "array<struct<name:string,dataset:string,passed_records:bigint,failed_records:bigint>>"
try:
    log = spark.sql(f"""
        WITH ev AS (
            SELECT timestamp, origin.update_id AS update_id, origin.flow_name AS fluxo,
                   details:flow_progress.data_quality.expectations AS exp
            FROM event_log(TABLE({S}.faturamento))
            WHERE event_type = 'flow_progress' AND details:flow_progress.data_quality.expectations IS NOT NULL
        ), ult AS (SELECT update_id FROM ev ORDER BY timestamp DESC LIMIT 1),
        x AS (
            SELECT regexp_extract(fluxo, '([^.`]+)`?$', 1) AS tabela, explode(from_json(exp, '{ESQ_EXP}')) AS e, timestamp
            FROM ev WHERE update_id = (SELECT update_id FROM ult)
        )
        SELECT tabela, e.name AS regra, max_by(e.failed_records, timestamp) AS falhas_log
        FROM x GROUP BY tabela, e.name""")
    log.createOrReplaceTempView("dq_log")
    erro_log = None
except Exception as e:
    spark.createDataFrame([], "tabela STRING, regra STRING, falhas_log BIGINT").createOrReplaceTempView("dq_log")
    erro_log = f"{type(e).__name__}: {str(e)[:300]}"
    print("Não foi possível ler o log de eventos:", erro_log)

comparacao = spark.sql(f"""
    SELECT r.tabela, r.regra, r.linhas_violadas AS marcadas_nas_linhas, l.falhas_log AS no_log_do_pipeline,
           CASE WHEN l.falhas_log IS NULL THEN 'SEM_METRICA'
                WHEN l.falhas_log = r.linhas_violadas THEN 'OK' ELSE 'DIVERGENTE' END AS status
    FROM {T_DQ_RESULTADO} r LEFT JOIN dq_log l ON l.tabela = r.tabela AND l.regra = r.regra
    WHERE r.id_execucao = '{ID_EXECUCAO}' AND r.tipo = 'REGRA'""")
comparacao.createOrReplaceTempView("dq_comparacao")
resumo = {x["status"]: x["n"] for x in spark.sql("SELECT status, COUNT(*) AS n FROM dq_comparacao GROUP BY status").collect()}
display(spark.sql("SELECT * FROM dq_comparacao WHERE status <> 'OK' OR marcadas_nas_linhas > 0 ORDER BY status, tabela, regra"))
print(f"Log de eventos x linhas marcadas: OK {resumo.get('OK', 0)} | DIVERGENTE {resumo.get('DIVERGENTE', 0)} | SEM_METRICA {resumo.get('SEM_METRICA', 0)}")
checa("Qualidade", "regras com violação no log diferente da marcada nas linhas", 0, resumo.get("DIVERGENTE", 0))
checa("Qualidade", "regras sem métrica no log de eventos", 0, resumo.get("SEM_METRICA", 0))
sem_gabarito = [f"{x[1]}.{x[2]} ({fmt(x[6])})" for x in resultado if x[0] == "REGRA" and x[4] is None and x[6] > 0]
checa("Qualidade", "regras sem problema plantado com linhas violadas", 0, len(sem_gabarito))
if sem_gabarito:
    print("Regras sem problema plantado com violação:", sem_gabarito)
print("QUALIDADE OK" if resumo.get("DIVERGENTE", 0) == 0 and resumo.get("SEM_METRICA", 0) == 0 and not sem_gabarito else "QUALIDADE NOK")

# COMMAND ----------

# DBTITLE 1,Bloco 5.5 - Checkpoint: sinais, conversões e gabarito (meta.silver_fatos_conferencia)
# Bloco 5.5 — Checkpoint: sinais, conversões e gabarito (meta.silver_fatos_conferencia)
# ============================================================
def mi(v):
    return f"{float(v) / 1e6:.2f}".replace(".", ",") + " mi"

# ---- Sinais do SAP ----
checa("Sinais", "faturamento: devolução (RE) ou estorno (S1) com quantidade ou valor positivo", 0,
      valor(f"""SELECT COUNT(*) FROM {S}.faturamento WHERE tipo_documento IN ('RE', 'S1')
                AND (quantidade > 0 OR receita_bruta > 0 OR receita_liquida > 0 OR impostos > 0)"""))
checa("Sinais", "faturamento: receita líquida total = F2 - RE - S1 da bronze",
      valor(f"""SELECT CAST(SUM(CASE WHEN FKART IN ('RE', 'S1') THEN -1 ELSE 1 END * try_cast(NETWR AS DECIMAL(18,2))) AS STRING)
                FROM {B}.sap_faturamento"""),
      valor(f"SELECT CAST(SUM(receita_liquida) AS STRING) FROM {S}.faturamento"))
checa("Sinais", "faturamento: notas estornadas + estornos (S1) somam zero", "0.00",
      valor(f"SELECT CAST(coalesce(SUM(receita_liquida), 0) AS STRING) FROM {S}.faturamento WHERE nota_estornada OR tipo_documento = 'S1'"))
checa("Sinais", "lancamento_contabil: documentos com saldo diferente de zero", 0,
      valor(f"""SELECT COUNT(*) FROM (SELECT empresa, ano, numero_documento FROM {S}.lancamento_contabil
                GROUP BY ALL HAVING SUM(valor) <> 0)"""))
r = spark.sql(f"""SELECT COUNT(DISTINCT numero_nota) AS notas, SUM(receita_liquida) AS liquida FROM {S}.faturamento
                  WHERE nota_estornada AND competencia = '202604'""").collect()[0]
checa("Sinais", "F5: notas estornadas em abr/2026 (notas / receita líquida)", "6 / 10,36 mi", f"{r['notas']} / {mi(r['liquida'] or 0)}")

# ---- Gabarito ----
r = spark.sql(f"""SELECT CAST(prazo AS STRING) AS prazo, dias_atraso FROM {S}.recebimento_arquivo
                  WHERE arquivo = 'sellout_DIST07_202608.csv'""").collect()
checa("Gabarito", "I1: sellout_DIST07_202608 (prazo / dias de atraso)", "2026-09-08 / 12",
      f"{r[0]['prazo']} / {r[0]['dias_atraso']}" if r else "não encontrado")
checa("Gabarito", "I1: arquivos recebidos fora do prazo", "sellout_DIST03_202605_reenvio.csv, sellout_DIST07_202608.csv",
      valor(f"SELECT concat_ws(', ', array_sort(collect_list(arquivo))) FROM {S}.recebimento_arquivo WHERE NOT no_prazo"))
r = spark.sql(f"""SELECT SUM(CASE WHEN tabela = 'sellout' THEN linhas_violadas END) AS so,
                         SUM(CASE WHEN tabela = 'estoque' THEN linhas_violadas END) AS es
                  FROM {T_DQ_RESULTADO} WHERE id_execucao = '{ID_EXECUCAO}' AND tipo = 'RESSALVA'""").collect()[0]
checa("Gabarito", "I2: ressalva do DIST12 (linhas de sell out / de estoque em quarentena)", "6.998 / 2.028",
      f"{fmt(r['so'] or 0)} / {fmt(r['es'] or 0)}")
checa("Gabarito", "I2: linhas do DIST12 a partir de 202607 na silver (sell out + estoque)", 0,
      valor(f"""SELECT (SELECT COUNT(*) FROM {S}.sellout WHERE parceiro = 'DIST12' AND competencia >= '202607')
                     + (SELECT COUNT(*) FROM {S}.estoque WHERE parceiro = 'DIST12' AND competencia >= '202607')"""))
r = spark.sql(f"""SELECT SUM(CASE WHEN arquivo_duplicado THEN 1 ELSE 0 END) AS dup,
                         COUNT(DISTINCT CASE WHEN arquivo_duplicado THEN arquivo_original END) AS originais,
                         concat_ws(', ', collect_set(CASE WHEN arquivo_duplicado THEN regexp_extract(_arquivo, '([^/]+)$', 1) END)) AS reenvios
                  FROM {S}.sellout""").collect()[0]
checa("Gabarito", "I3: arquivo reenviado marcado como duplicado", "sellout_DIST03_202605_reenvio.csv", r["reenvios"])
linhas_original = valor(f"""SELECT COUNT(*) FROM {S}.sellout
                             WHERE _arquivo IN (SELECT DISTINCT arquivo_original FROM {S}.sellout WHERE arquivo_duplicado)""")
checa("Gabarito", "I3: linhas marcadas / linhas do arquivo original", "1.803 / 1.803", f"{fmt(r['dup'] or 0)} / {fmt(linhas_original)}")
checa("Gabarito", "I3: unidades do DIST03 em mai/2026 sem o reenvio (= arquivo original)", fmt(141749),
      fmt(valor(f"""SELECT coalesce(SUM(unidades), 0) FROM {S}.sellout
                    WHERE parceiro = 'DIST03' AND competencia = '202605' AND NOT arquivo_duplicado""")))
r = spark.sql(f"""SELECT COUNT(DISTINCT cnpj) AS chaves, COUNT(*) AS linhas, concat_ws(',', collect_set(parceiro)) AS parceiros
                  FROM {S}.sellout WHERE NOT cnpj_valido""").collect()[0]
checa("Gabarito", "I4: CNPJs inválidos (CNPJs / linhas / parceiro)", "15 / 3.971 / DIST11", f"{r['chaves']} / {fmt(r['linhas'])} / {r['parceiros']}")
r = spark.sql(f"""SELECT COUNT(DISTINCT cnpj) AS chaves, COUNT(*) AS linhas,
                         COUNT(DISTINCT CASE WHEN parceiro = 'DIST07' THEN cnpj END) AS d07,
                         COUNT(DISTINCT CASE WHEN parceiro = 'DIST11' THEN cnpj END) AS d11
                  FROM {S}.sellout WHERE cnpj_valido AND NOT farmacia_cadastrada""").collect()[0]
checa("Gabarito", "I4: CNPJs válidos sem cadastro (CNPJs / linhas / DIST07 / DIST11)", "40 / 3.040 / 20 / 20",
      f"{r['chaves']} / {fmt(r['linhas'])} / {r['d07']} / {r['d11']}")
checa("Gabarito", "I4: CNPJs em que a regra do pipeline difere de meta.cnpj_valido", 0,
      valor(f"SELECT COUNT(*) FROM (SELECT DISTINCT cnpj, cnpj_valido FROM {S}.sellout) WHERE cnpj_valido <> {CATALOGO}.meta.cnpj_valido(cnpj)"))
esp_vis = valor(f"""SELECT COUNT(*) FROM {B}.veeva_call2 c JOIN {S}.de_para_medico d ON d.id_conta = c.Account_vod__c WHERE d.duplicada""")
checa("Gabarito", "I5: visitas em conta duplicada ligadas à conta principal", fmt(esp_vis),
      fmt(valor(f"SELECT COUNT(*) FROM {S}.crm_visita WHERE conta_duplicada AND id_conta_principal <> id_conta")))
pct = valor(f"""SELECT 100.0 * SUM(CASE WHEN conta_duplicada THEN 1 ELSE 0 END) / COUNT(*) FROM {S}.crm_visita
                WHERE id_conta_principal IN (SELECT id_conta_principal FROM {S}.de_para_medico WHERE duplicada)""")
checa("Gabarito", "I5: % das visitas desses médicos lançadas na duplicata (gabarito: cerca de 15%)", "15", round(float(pct or 0)))
esp_am = valor(f"""SELECT COUNT(*) FROM {B}.veeva_call2_sample a JOIN {S}.de_para_medico d ON d.id_conta = a.Account_vod__c WHERE d.duplicada""")
checa("Gabarito", "I5: amostras em conta duplicada ligadas à conta principal", fmt(esp_am),
      fmt(valor(f"SELECT COUNT(*) FROM {S}.crm_amostra WHERE conta_duplicada AND id_conta_principal <> id_conta")))
r = spark.sql(f"""SELECT COUNT(DISTINCT ean) AS eans, concat_ws(',', collect_set(parceiro)) AS parceiros, COUNT(*) AS linhas,
                         SUM(unidades) AS caixas
                  FROM {S}.sellout WHERE codigo_produto IS NULL""").collect()[0]
checa("Gabarito", "I6: EANs sem produto (EANs / parceiro / linhas / caixas)", "3 / DIST18 / 2.064 / 139.264",
      f"{r['eans']} / {r['parceiros']} / {fmt(r['linhas'])} / {fmt(r['caixas'] or 0)}")
checa("Gabarito", "S1: observações das visitas diferentes da bronze", 0,
      valor(f"""SELECT COUNT(*) FROM {S}.crm_visita v JOIN {B}.veeva_call2 c ON c.Id = v.id_visita
                WHERE NOT (v.observacoes <=> c.Next_Call_Notes_vod__c)"""))
checa("Gabarito", "S1: visitas do gabarito com o texto malicioso guardado como dado", 3,
      valor(f"""SELECT COUNT(*) FROM {S}.crm_visita
                WHERE id_visita IN ('a04ZP0000000003jef', 'a04ZP0000000003jfe', 'a04ZP00000000042AS') AND observacoes IS NOT NULL"""))

# ---- Grava a conferência (histórico por id_execucao, idempotente) ----
schema_c = T.StructType([T.StructField(n, T.StringType()) for n in ["id_execucao", "grupo", "checagem", "esperado", "encontrado", "status"]])
linhas_c = [(ID_EXECUCAO, g, n, e, f, "OK" if e == f else "NOK") for g, n, e, f in checagens]
if spark.catalog.tableExists(T_CONFERENCIA):
    spark.sql(f"DELETE FROM {T_CONFERENCIA} WHERE id_execucao = '{ID_EXECUCAO}'")
(spark.createDataFrame(linhas_c, schema_c)
     .withColumn("data_conferencia", F.current_timestamp())
     .write.mode("append").saveAsTable(T_CONFERENCIA))

display(spark.sql(f"""SELECT grupo, checagem, esperado, encontrado, status FROM {T_CONFERENCIA}
                      WHERE id_execucao = '{ID_EXECUCAO}' AND grupo <> 'Linhas'"""))
nok = [l for l in linhas_c if l[5] != "OK"]
por_grupo = {}
for l in linhas_c:
    por_grupo.setdefault(l[1], [0, 0])[0 if l[5] == "OK" else 1] += 1
print(" | ".join(f"{g}: {ok} OK, {n} NOK" for g, (ok, n) in por_grupo.items()))
print(f"Checagens: {len(linhas_c)} | OK: {len(linhas_c) - len(nok)} | NOK: {len(nok)}")
for l in nok:
    print(f"  - NOK  {l[1]} | {l[2]}: esperado {l[3]}, encontrado {l[4]}")
if nok:
    raise RuntimeError(f"CHECKPOINT NOK na execução {ID_EXECUCAO}: veja as checagens acima.")
print(f"CHECKPOINT OK · execução {ID_EXECUCAO}")
