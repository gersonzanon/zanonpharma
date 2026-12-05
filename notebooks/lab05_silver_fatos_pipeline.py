# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 05 · Pipeline da silver de fatos (Lakeflow) — ZanonPharma
# MAGIC Código-fonte do pipeline declarativo `lab05_silver_fatos` (catálogo `zanonpharma`, schema padrão `silver`). **Não rode este notebook célula a célula:** ele é executado pelo pipeline (Bloco 5.2 do roteiro).
# MAGIC
# MAGIC - Cada tabela é uma *materialized view* lida da bronze (Lab 3), com os **nomes de negócio do dicionário** (`meta.dicionario_origem`, Lab 4), **tipos corretos** e **sinais do SAP**.
# MAGIC - Cada regra de qualidade vira uma **expectation** que só avisa (não descarta a linha) e é marcada na própria linha: `dq_regras` (regras violadas) e `dq_ok`.
# MAGIC - O catálogo das regras fica em `meta.dq_regra`; o notebook `lab05_silver_fatos` consolida o resultado em `meta.dq_resultado`.
# MAGIC - Os 12 arquivos do DIST12 continuam na quarentena (decisão de 01/12/2026); a lacuna vira ressalva no `meta.dq_resultado`.
# MAGIC
# MAGIC | Bloco | Conteúdo |
# MAGIC |---|---|
# MAGIC | 5.2a | Configuração, dicionário e funções de apoio |
# MAGIC | 5.2b | Referências do SAP e regras comerciais (6 tabelas) |
# MAGIC | 5.2c | SAP e BPC: faturamento, pedido, lançamento contábil, meta e orçamento |
# MAGIC | 5.2d | Distribuidores: recebimento dos arquivos, sell out (5 layouts) e estoque (4 layouts) |
# MAGIC | 5.2e | Auditorias de mercado: dispensação e prescrição |
# MAGIC | 5.2f | Veeva CRM: visitas, amostras, consentimento, campanhas e eventos |
# MAGIC | 5.2g | Workday e relatórios gerenciais |
# MAGIC | 5.2h | Catálogo das regras (`meta.dq_regra`) |

# COMMAND ----------

# DBTITLE 1,Bloco 5.2a - Configuração, dicionário e funções de apoio
# Bloco 5.2a — Configuração, dicionário e funções de apoio
# ============================================================
import re
from pyspark.sql import functions as F, Window as W

try:                                           # Lakeflow Spark Declarative Pipelines (nome atual)
    from pyspark import pipelines as dp
except ImportError:                            # nome antigo (Delta Live Tables)
    import dlt as dp
MV = getattr(dp, "materialized_view", None) or dp.table

C = "zanonpharma"
B = f"{C}.bronze"
S = f"{C}.silver"
M = f"{C}.meta"

LINHAGEM = {"_arquivo", "_lote", "_dt_carga", "_id_execucao", "_rescued_data"}
ORDEM_LOTE = "CASE WHEN _lote = 'carga_inicial' THEN '0000-00' ELSE substring(_lote, 7) END"

def nome_bronze(coluna):
    """Mesmo nome que o Lab 3 deu à coluna na bronze (Delta não aceita espaço, parênteses etc.)."""
    return re.sub(r"[ ,;{}()\n\t=]+", "_", coluna).strip("_")

# ---- Dicionário de dados da origem (gravado no Lab 4): campo técnico -> nome de negócio, por família de arquivo ----
TRAD = {}
for r in spark.read.table(f"{M}.dicionario_origem").select("arquivo", "campo", "nome_negocio").collect():
    TRAD.setdefault(r["arquivo"], {})[nome_bronze(r["campo"])] = r["nome_negocio"]

def familia_sellout(layout):
    achou = [a for a in TRAD if a.startswith("sellout_") and f"(layout {layout}:" in a]
    return achou[0] if len(achou) == 1 else f"sellout layout {layout} (não encontrado)"

# Tabela bronze -> família no dicionário
FAMILIA = {
    "sap_plano_contas": "sap_plano_contas.csv", "sap_centro_custo": "sap_centro_custo.csv",
    "sap_acordos_rebate": "sap_acordos_rebate.csv", "sap_custo_padrao": "sap_custo_padrao.csv",
    "regras_mix_minimo": "mix_minimo.csv", "regras_concorrentes": "concorrentes.csv",
    "sap_faturamento": "sap_faturamento_*.csv", "sap_pedidos": "sap_pedidos_*.csv", "sap_acdoca": "sap_acdoca_*.csv",
    "bpc_meta_vendas": "bpc_meta_vendas_*.csv", "bpc_orcamento": "bpc_orcamento_*.csv",
    "dist_log_recebimento_sftp": "log_recebimento_sftp.csv",
    "dist_sellout_l1": familia_sellout("L1"), "dist_sellout_l2": familia_sellout("L2"),
    "dist_sellout_l3": familia_sellout("L3"), "dist_sellout_l4": familia_sellout("L4"),
    "dist_sellout_l5": familia_sellout("L5"),
    "dist_estoque_l1": "estoque_<COD>_*.csv", "dist_estoque_l2": "estoque_<COD>_*.csv",
    "dist_estoque_l3": "estoque_<COD>_*.csv", "dist_estoque_l4": "estoque_<COD>_*.csv",
    "auditoria_dispensacao": "auditoria_dispensacao_*.csv", "auditoria_prescricao": "auditoria_prescricao_*.csv",
    "veeva_call2": "veeva_call2_vod__c_*.csv", "veeva_call2_sample": "veeva_call2_sample_vod__c_*.csv",
    "veeva_multichannel_consent": "veeva_multichannel_consent_vod__c.csv", "veeva_campaign": "veeva_campaign_vod__c.csv",
    "veeva_campaign_target": "veeva_campaign_target_vod__c.csv",
    "veeva_multichannel_activity_line": "veeva_multichannel_activity_line_vod__c_*.csv",
    "veeva_medical_event": "veeva_medical_event_vod__c.csv", "veeva_event_attendee": "veeva_event_attendee_vod__c.csv",
    "workday_performance_review": "workday_performance_review_*.csv", "workday_job_requisitions": "workday_job_requisitions.csv",
    "workday_engagement_survey": "workday_engagement_survey_2026.csv",
    "workday_engagement_survey_questions": "workday_engagement_survey_questions.csv",
    "relatorio_comercial": "relatorio_comercial_*.csv", "relatorio_headcount_reportado": "headcount_reportado_*.csv",
}

def stg(tabela):
    """Bronze com os nomes de negócio do dicionário (ainda em texto) + linhagem. Para se faltar tradução."""
    trad = TRAD.get(FAMILIA[tabela])
    if not trad:
        raise ValueError(f"DICIONÁRIO: família ausente para bronze.{tabela} ({FAMILIA[tabela]})")
    df = spark.read.table(f"{B}.{tabela}")
    colunas = [c for c in df.columns if c not in LINHAGEM]
    falta = [c for c in colunas if c not in trad]
    if falta:
        raise ValueError(f"DICIONÁRIO: colunas sem tradução em bronze.{tabela}: {falta}")
    return df.select(*[F.col(f"`{c}`").alias(trad[c]) for c in colunas],
                     "_arquivo", "_lote", F.expr(ORDEM_LOTE).alias("_ordem_lote"))

def ultimo_lote(df):
    """Arquivos que vêm completos em cada lote (foto): vale o último lote."""
    ult = df.agg(F.max("_ordem_lote").alias("_ult"))
    return df.join(ult, F.col("_ordem_lote") == F.col("_ult")).drop("_ult")

# ---- Conversões (texto da bronze -> tipo da silver; o que não converte vira nulo e a regra marca) ----
def d_sap(c):  return f"to_date(try_to_timestamp({c}, 'yyyyMMdd'))"            # 20260315
def d_iso(c):  return f"to_date(try_to_timestamp({c}, 'yyyy-MM-dd'))"           # 2026-03-15
def ts(c):     return f"try_cast({c} AS TIMESTAMP)"                             # Veeva em UTC (2026-03-15T13:15:00.000Z)
def dec(c):    return f"try_cast({c} AS DECIMAL(18,2))"                         # ponto decimal
def dec_br(c): return f"try_cast(replace({c}, ',', '.') AS DECIMAL(18,2))"     # vírgula decimal
def inteiro(c): return f"try_cast({c} AS BIGINT)"
COMP_ARQ = "regexp_extract(_arquivo, '_([0-9]{6})(_reenvio)?[.]csv$', 1)"     # competência no nome do arquivo
PARCEIRO = "regexp_extract(_arquivo, '_((DIST|REDE)[0-9]{2})_', 1)"

def cnpj_ok(c):
    """Mesma regra da função meta.cnpj_valido (Lab 4): 14 dígitos, não repetidos, dígitos verificadores corretos."""
    def soma(pesos):
        return " + ".join(f"try_cast(substr({c}, {i + 1}, 1) AS INT) * {p}" for i, p in enumerate(pesos))
    p1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    p2 = [6] + p1
    return f"""CASE
        WHEN {c} IS NULL OR {c} NOT RLIKE '^[0-9]{{14}}$' THEN false
        WHEN length(replace({c}, substr({c}, 1, 1), '')) = 0 THEN false
        ELSE try_cast(substr({c}, 13, 1) AS INT) = CASE WHEN ({soma(p1)}) % 11 < 2 THEN 0 ELSE 11 - ({soma(p1)}) % 11 END
         AND try_cast(substr({c}, 14, 1) AS INT) = CASE WHEN ({soma(p2)}) % 11 < 2 THEN 0 ELSE 11 - ({soma(p2)}) % 11 END
    END"""

# ---- Cadastros do Lab 4 usados como referência ----
def ref(tabela, coluna, onde="true"):
    return spark.read.table(f"{S}.{tabela}").where(onde).select(F.col(coluna).alias("_k")).distinct()

def marca(df, coluna, referencia, flag, pequena=True):
    """Acrescenta a coluna booleana `flag`: o valor de `coluna` existe na referência?"""
    r = referencia.withColumn(flag, F.lit(True))
    r = F.broadcast(r) if pequena else r
    return (df.join(r, F.col(coluna) == F.col("_k"), "left").drop("_k")
              .withColumn(flag, F.coalesce(F.col(flag), F.lit(False))))

def contas_veeva():
    """Farmácias e médicos atuais (Lab 4), com o tipo e a conta principal do médico (I5)."""
    far = spark.read.table(f"{S}.farmacia").where("atual").select("id_conta", F.lit("Farmácia").alias("tipo_conta"))
    med = spark.read.table(f"{S}.medico").where("atual").select("id_conta", F.lit("Médico").alias("tipo_conta"))
    dpm = spark.read.table(f"{S}.de_para_medico").select("id_conta", "id_conta_principal", "duplicada")
    return (far.unionByName(med).join(dpm, "id_conta", "left")
               .select(F.col("id_conta").alias("_conta"), "tipo_conta",
                       F.coalesce("id_conta_principal", "id_conta").alias("id_conta_principal"),
                       F.coalesce("duplicada", F.lit(False)).alias("conta_duplicada")))

def com_conta(df, coluna="id_conta"):
    """Tipo da conta, conta principal (médicos duplicados ligados à principal) e se a conta existe."""
    out = df.join(contas_veeva(), F.col(coluna) == F.col("_conta"), "left")
    return (out.withColumn("conta_cadastrada", F.col("_conta").isNotNull()).drop("_conta")
               .withColumn("id_conta_principal", F.coalesce("id_conta_principal", F.col(coluna)))
               .withColumn("conta_duplicada", F.coalesce("conta_duplicada", F.lit(False))))

# ---- Catálogo das regras e decorador das tabelas silver ----
REGRAS = {}   # tabela -> {regra: (expressão SQL que precisa ser verdadeira, descrição, código do gabarito)}

def silver(nome, comentario, regras):
    """
    Materialized view com expectations que só avisam (a linha nunca é descartada).
    A mesma regra marca a linha: dq_regras = regras violadas; dq_ok = nenhuma violada.
    """
    REGRAS[nome] = regras
    expect = {r: f"coalesce(({e}), false)" for r, (e, _, _) in regras.items()}
    def decorador(fn):
        def corpo():
            df = fn()
            violadas = [F.when(~F.expr(expect[r]), F.lit(r)) for r in regras]
            arr = F.filter(F.array(*violadas), lambda x: x.isNotNull())
            return (df.drop("_ordem_lote")
                      .withColumn("dq_regras", arr)
                      .withColumn("dq_ok", F.size("dq_regras") == 0))
        corpo.__name__ = nome
        alvo = dp.expect_all(expect)(corpo)
        return MV(name=nome, comment=comentario)(alvo)
    return decorador

# COMMAND ----------

# DBTITLE 1,Bloco 5.2b - Referências do SAP e regras comerciais
# Bloco 5.2b — Referências do SAP e regras comerciais (cadastros de lote único: vale o último lote)
# ============================================================
@silver("conta_contabil", "Plano de contas do SAP (SKA1)", {
    "conta_preenchida": ("conta IS NOT NULL AND descricao_conta IS NOT NULL", "Conta e descrição preenchidas", None)})
def conta_contabil():
    return ultimo_lote(stg("sap_plano_contas")).select("plano_contas", "conta", "descricao_conta", "_arquivo", "_lote", "_ordem_lote")

@silver("centro_custo", "Centros de custo do SAP (CSKS); KOSTL = Cost_Center do Workday sem prefixo e hífens", {
    "vigencia_valida": ("inicio_vigencia IS NOT NULL AND fim_vigencia >= inicio_vigencia", "Vigência com início e fim coerentes", None)})
def centro_custo():
    return ultimo_lote(stg("sap_centro_custo")).selectExpr(
        "area_contabilidade_custos", "centro_custo", "descricao_centro_custo", "centro_lucro",
        f"{d_sap('inicio_vigencia')} AS inicio_vigencia", f"{d_sap('fim_vigencia')} AS fim_vigencia",
        "_arquivo", "_lote", "_ordem_lote")

@silver("acordo_comercial", "Acordos de rebate e verbas do SAP (ZREB, ZVTR, ZVAS, ZENX)", {
    "tipo_acordo_valido": ("tipo_acordo IN ('ZREB', 'ZVTR', 'ZVAS', 'ZENX')", "Tipo de acordo conhecido", None),
    "valores_convertidos": ("percentual_rebate IS NOT NULL AND valor_fixo_mensal IS NOT NULL", "Percentual e valor fixo convertidos", None),
    "vigencia_valida": ("inicio_vigencia IS NOT NULL AND fim_vigencia >= inicio_vigencia", "Vigência com início e fim coerentes", None),
    "cliente_cadastrado": ("cliente_cadastrado", "Cliente existe no cadastro do SAP (silver.cliente)", None)})
def acordo_comercial():
    df = ultimo_lote(stg("sap_acordos_rebate")).selectExpr(
        "numero_acordo", "tipo_acordo",
        """CASE tipo_acordo WHEN 'ZREB' THEN 'Rebate' WHEN 'ZVTR' THEN 'Verba de trade'
                            WHEN 'ZVAS' THEN 'Verba de associativismo' WHEN 'ZENX' THEN 'Enxoval' END AS descricao_tipo_acordo""",
        "codigo_cliente", "base_calculo",
        "try_cast(percentual_rebate AS DECIMAL(9,4)) AS percentual_rebate",
        f"{dec('valor_fixo_mensal')} AS valor_fixo_mensal", "moeda",
        f"{d_sap('inicio_vigencia')} AS inicio_vigencia", f"{d_sap('fim_vigencia')} AS fim_vigencia",
        "periodicidade_pagamento", "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "codigo_cliente", ref("cliente", "codigo_cliente", "atual"), "cliente_cadastrado")

@silver("custo_padrao", "Custo padrão por produto, centro e ano (SAP MBEW)", {
    "custo_convertido": ("custo_padrao IS NOT NULL AND custo_padrao > 0", "Custo convertido e positivo", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def custo_padrao():
    df = ultimo_lote(stg("sap_custo_padrao")).selectExpr(
        "codigo_produto", "centro_avaliacao", "try_cast(ano AS INT) AS ano",
        f"{dec('custo_padrao')} AS custo_padrao", "try_cast(unidade_preco AS INT) AS unidade_preco",
        "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

@silver("mix_minimo", "Mix mínimo obrigatório por cluster de farmácia", {
    "vigencia_valida": ("inicio IS NOT NULL AND fim >= inicio", "Vigência com início e fim coerentes", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def mix_minimo():
    df = ultimo_lote(stg("regras_mix_minimo")).selectExpr(
        "cluster_pdv", "codigo_produto", f"{d_sap('inicio')} AS inicio", f"{d_sap('fim')} AS fim",
        "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

@silver("concorrente", "Laboratórios concorrentes por molécula", {
    "chave_preenchida": ("laboratorio IS NOT NULL AND molecula IS NOT NULL", "Laboratório e molécula preenchidos", None)})
def concorrente():
    return ultimo_lote(stg("regras_concorrentes")).select("laboratorio", "molecula", "tipo_portfolio", "_arquivo", "_lote", "_ordem_lote")

# COMMAND ----------

# DBTITLE 1,Bloco 5.2c - SAP e BPC: faturamento, pedido, lançamento contábil, meta e orçamento
# Bloco 5.2c — SAP e BPC: faturamento, pedido, lancamento_contabil, meta_vendas e orcamento (movimento: todos os lotes)
# ============================================================
@silver("faturamento", "Notas fiscais do SAP (VBRK/VBRP); RE (devolução) e S1 (estorno) com sinal negativo", {
    "tipo_documento_valido": ("tipo_documento IN ('F2', 'RE', 'S1')", "Tipo de documento F2, RE ou S1", None),
    "data_valida": ("data_faturamento IS NOT NULL AND competencia = competencia_arquivo", "Data convertida e no mês do arquivo", None),
    "valores_convertidos": ("quantidade IS NOT NULL AND receita_bruta IS NOT NULL AND desconto IS NOT NULL "
                            "AND receita_liquida IS NOT NULL AND impostos IS NOT NULL", "Quantidade e valores convertidos", None),
    "liquido_confere": ("abs(receita_bruta - desconto - receita_liquida) <= 0.01", "Receita líquida = bruta - desconto", None),
    "cliente_cadastrado": ("cliente_cadastrado", "Cliente existe no SAP (silver.cliente)", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def faturamento():
    df = (stg("sap_faturamento")
          .withColumn("sinal", F.expr("CASE WHEN tipo_documento IN ('RE', 'S1') THEN -1 ELSE 1 END"))
          .selectExpr(
              "numero_nota", "item_nota", "tipo_documento",
              "CASE tipo_documento WHEN 'F2' THEN 'Venda' WHEN 'RE' THEN 'Devolução' WHEN 'S1' THEN 'Estorno' END AS descricao_tipo_documento",
              f"{d_sap('data_faturamento')} AS data_faturamento",
              f"date_format({d_sap('data_faturamento')}, 'yyyyMM') AS competencia",
              "substr(regexp_extract(_arquivo, '_([0-9]{8})[.]csv$', 1), 1, 6) AS competencia_arquivo",
              "org_vendas", "canal_distribuicao", "centro", "codigo_cliente", "codigo_produto", "lote", "sinal",
              f"{inteiro('quantidade')} * sinal AS quantidade", "unidade",
              f"CAST({dec('receita_bruta')} * sinal AS DECIMAL(18,2)) AS receita_bruta",
              f"CAST({dec('desconto')} * sinal AS DECIMAL(18,2)) AS desconto",
              f"CAST({dec('receita_liquida')} * sinal AS DECIMAL(18,2)) AS receita_liquida",
              f"CAST({dec('impostos')} * sinal AS DECIMAL(18,2)) AS impostos",
              "moeda", "coalesce(nota_estornada = 'X', false) AS nota_estornada",
              "numero_pedido", "documento_referencia", "_arquivo", "_lote", "_ordem_lote"))
    df = marca(df, "codigo_cliente", ref("cliente", "codigo_cliente", "atual"), "cliente_cadastrado")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

@silver("pedido", "Itens de pedido do SAP (VBAK/VBAP): pedido, confirmado e cortado", {
    "data_valida": ("data_pedido IS NOT NULL", "Data do pedido convertida", None),
    "quantidades_convertidas": ("qtd_pedida IS NOT NULL AND qtd_confirmada IS NOT NULL", "Quantidades convertidas", None),
    "confirmado_ate_pedido": ("qtd_confirmada <= qtd_pedida", "Quantidade confirmada não passa da pedida", None),
    "cliente_cadastrado": ("cliente_cadastrado", "Cliente existe no SAP (silver.cliente)", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def pedido():
    df = stg("sap_pedidos").selectExpr(
        "numero_pedido", "item_pedido", f"{d_sap('data_pedido')} AS data_pedido",
        f"date_format({d_sap('data_pedido')}, 'yyyyMM') AS competencia",
        "codigo_cliente", "codigo_produto",
        f"{inteiro('qtd_pedida')} AS qtd_pedida", f"{inteiro('qtd_confirmada')} AS qtd_confirmada",
        f"{inteiro('qtd_pedida')} - {inteiro('qtd_confirmada')} AS qtd_cortada",
        f"{inteiro('qtd_pedida')} > {inteiro('qtd_confirmada')} AS item_cortado",
        "unidade", "motivo_recusa", "_arquivo", "_lote", "_ordem_lote")
    df = marca(df, "codigo_cliente", ref("cliente", "codigo_cliente", "atual"), "cliente_cadastrado")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

@silver("lancamento_contabil", "Lançamentos contábeis do SAP (ACDOCA); sinal de origem: débito +, crédito -", {
    "data_valida": ("data_lancamento IS NOT NULL AND competencia IS NOT NULL", "Data e período convertidos", None),
    "valor_convertido": ("valor IS NOT NULL", "Valor convertido", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no plano de contas (silver.conta_contabil)", None),
    "centro_custo_cadastrado": ("centro_custo IS NULL OR centro_custo_cadastrado", "Centro de custo, quando informado, existe", None),
    "cliente_cadastrado": ("codigo_cliente IS NULL OR cliente_cadastrado", "Cliente, quando informado, existe no SAP", None)})
def lancamento_contabil():
    df = stg("sap_acdoca").selectExpr(
        "empresa", "try_cast(ano AS INT) AS ano", "try_cast(periodo AS INT) AS periodo",
        "concat(ano, lpad(cast(try_cast(periodo AS INT) AS STRING), 2, '0')) AS competencia",
        "numero_documento", "linha_documento", f"{d_sap('data_lancamento')} AS data_lancamento", "tipo_documento",
        """CASE tipo_documento WHEN 'RV' THEN 'Faturamento' WHEN 'SA' THEN 'Lançamento manual'
                               WHEN 'KZ' THEN 'Pagamento' END AS descricao_tipo_documento""",
        "conta", "centro_lucro", "centro_custo", f"{dec('valor')} AS valor", "moeda", "codigo_cliente",
        "grupo_mercadoria", "documento_origem", "historico", "_arquivo", "_lote", "_ordem_lote")
    df = marca(df, "conta", spark.read.table("conta_contabil").select(F.col("conta").alias("_k")).distinct(), "conta_cadastrada")
    df = marca(df, "centro_custo", spark.read.table("centro_custo").select(F.col("centro_custo").alias("_k")).distinct(), "centro_custo_cadastrado")
    return marca(df, "codigo_cliente", ref("cliente", "codigo_cliente", "atual"), "cliente_cadastrado")

@silver("meta_vendas", "Meta de vendas do SAP BPC por mês, cliente e produto (formato longo)", {
    "competencia_valida": ("mes IS NOT NULL", "Período AAAA.MM convertido", None),
    "indicador_valido": ("indicador IN ('QTD_META', 'VLR_META_LIQ')", "Indicador QTD_META ou VLR_META_LIQ", None),
    "valor_convertido": ("valor IS NOT NULL", "Valor convertido", None),
    "cliente_cadastrado": ("cliente_cadastrado", "Cliente existe no SAP (silver.cliente)", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def meta_vendas():
    df = stg("bpc_meta_vendas").selectExpr(
        "versao", "periodo", "replace(periodo, '.', '') AS competencia",
        "to_date(try_to_timestamp(periodo, 'yyyy.MM')) AS mes",
        "empresa", "codigo_cliente", "codigo_produto", "indicador", f"{dec('valor')} AS valor",
        "_arquivo", "_lote", "_ordem_lote")
    df = marca(df, "codigo_cliente", ref("cliente", "codigo_cliente", "atual"), "cliente_cadastrado")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

@silver("orcamento", "Orçamento do SAP BPC por mês, regional, canal e produto (formato longo)", {
    "competencia_valida": ("mes IS NOT NULL", "Período AAAA.MM convertido", None),
    "conta_valida": ("conta_orcamento IN ('RECEITA_BRUTA', 'DESCONTOS', 'RECEITA_LIQUIDA', 'CPV')", "Conta do orçamento conhecida", None),
    "valor_convertido": ("valor IS NOT NULL", "Valor convertido", None),
    "produto_cadastrado": ("produto_cadastrado", "Produto existe no SAP (silver.produto)", None)})
def orcamento():
    df = stg("bpc_orcamento").selectExpr(
        "versao", "periodo", "replace(periodo, '.', '') AS competencia",
        "to_date(try_to_timestamp(periodo, 'yyyy.MM')) AS mes",
        "empresa", "regional", "canal", "codigo_produto", "conta_orcamento", f"{dec('valor')} AS valor",
        "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "codigo_produto", ref("produto", "codigo_produto"), "produto_cadastrado")

# COMMAND ----------

# DBTITLE 1,Bloco 5.2d - Distribuidores: recebimento, sell out (5 layouts) e estoque (4 layouts)
# Bloco 5.2d — Distribuidores: recebimento_arquivo, sellout e estoque
# ============================================================
@silver("recebimento_arquivo", "Log do SFTP: prazo (5º dia útil) e atraso de cada arquivo de sell out", {
    "datas_validas": ("prazo IS NOT NULL AND recebido_em IS NOT NULL", "Prazo e recebimento convertidos", None),
    "recebido_no_prazo": ("no_prazo", "Arquivo recebido até o prazo", "I1")})
def recebimento_arquivo():
    return stg("dist_log_recebimento_sftp").selectExpr(
        "codigo_parceiro", "arquivo", "competencia",
        f"{d_iso('prazo')} AS prazo",
        "try_to_timestamp(recebido_em, 'yyyy-MM-dd HH:mm') AS recebido_em",
        f"greatest(datediff(to_date(try_to_timestamp(recebido_em, 'yyyy-MM-dd HH:mm')), {d_iso('prazo')}), 0) AS dias_atraso",
        f"to_date(try_to_timestamp(recebido_em, 'yyyy-MM-dd HH:mm')) <= {d_iso('prazo')} AS no_prazo",
        f"{inteiro('linhas')} AS linhas_informadas", "_arquivo", "_lote", "_ordem_lote")

COLS_SELLOUT = ["layout", "parceiro", "competencia", "competencia_arquivo", "codigo_loja", "cnpj", "ean",
                "codigo_produto_distribuidor", "inicio_periodo", "fim_periodo", "unidades", "valor", "base_valor",
                "_arquivo", "_lote", "_ordem_lote"]

def sellout_layout(tabela, layout, fmt_comp, valor_br):
    """Um layout de sell out no formato comum (a competência vem da coluna de data de cada layout)."""
    df = stg(tabela)
    col_comp = "inicio_periodo" if layout == "L5" else "competencia"
    return df.selectExpr(
        f"'{layout}' AS layout", f"{PARCEIRO} AS parceiro",
        f"date_format(try_to_timestamp({col_comp}, '{fmt_comp}'), 'yyyyMM') AS competencia",
        f"{COMP_ARQ} AS competencia_arquivo",
        "codigo_loja" if layout == "L5" else "CAST(NULL AS STRING) AS codigo_loja",
        "cnpj_farmacia AS cnpj",
        "CAST(NULL AS STRING) AS ean" if layout == "L4" else "ean",
        "codigo_produto_distribuidor" if layout == "L4" else "CAST(NULL AS STRING) AS codigo_produto_distribuidor",
        f"{d_iso('inicio_periodo')} AS inicio_periodo" if layout == "L5" else "CAST(NULL AS DATE) AS inicio_periodo",
        f"{d_iso('fim_periodo')} AS fim_periodo" if layout == "L5" else "CAST(NULL AS DATE) AS fim_periodo",
        f"{inteiro('unidades')} AS unidades",
        f"{dec_br('valor') if valor_br else dec('valor')} AS valor",
        "'Preço máximo ao consumidor (loja)' AS base_valor" if layout == "L5" else "'Venda do distribuidor à farmácia' AS base_valor",
        "_arquivo", "_lote", "_ordem_lote")

def de_para_l4():
    return (spark.read.table(f"{S}.de_para_ean").where("origem = 'DISTRIBUIDOR'")
                 .select(F.col("codigo_parceiro").alias("_p"), F.col("codigo_origem").alias("_c"), F.col("ean").alias("_ean")))

def com_ean_l4(df):
    """L4: código do produto do distribuidor -> EAN pelo de-para do Lab 4."""
    d = F.broadcast(de_para_l4())
    return (df.join(d, (F.col("parceiro") == F.col("_p")) & (F.col("codigo_produto_distribuidor") == F.col("_c")), "left")
              .withColumn("ean", F.coalesce("ean", "_ean")).drop("_p", "_c", "_ean"))

def com_produto(df):
    p = F.broadcast(spark.read.table(f"{S}.produto").select(F.col("ean").alias("_e"), F.col("codigo_produto")))
    return df.join(p, F.col("ean") == F.col("_e"), "left").drop("_e")

@silver("sellout", "Sell out dos distribuidores (L1 a L4) e das redes (L5) num formato só; sem os 12 arquivos do DIST12 em quarentena (I2)", {
    "competencia_valida": ("competencia IS NOT NULL AND competencia = competencia_arquivo", "Competência convertida e igual à do arquivo", None),
    "unidades_convertidas": ("unidades IS NOT NULL", "Unidades convertidas", None),
    "valor_convertido": ("valor IS NOT NULL", "Valor convertido", None),
    "cnpj_valido": ("cnpj_valido", "CNPJ com dígitos verificadores corretos", "I4"),
    "farmacia_cadastrada": ("NOT cnpj_valido OR farmacia_cadastrada", "CNPJ válido existe no cadastro de farmácias (Veeva)", "I4"),
    "produto_identificado": ("codigo_produto IS NOT NULL", "EAN (ou código do distribuidor) com produto no SAP", "I6"),
    "arquivo_unico": ("NOT arquivo_duplicado", "Arquivo não é reenvio de outro com o mesmo conteúdo (SHA-256)", "I3")})
def sellout():
    df = (sellout_layout("dist_sellout_l1", "L1", "yyyy-MM", False)
          .unionByName(sellout_layout("dist_sellout_l2", "L2", "MM/yyyy", True))
          .unionByName(sellout_layout("dist_sellout_l3", "L3", "dd/MM/yyyy", False))
          .unionByName(sellout_layout("dist_sellout_l4", "L4", "yyyyMM", False))
          .unionByName(sellout_layout("dist_sellout_l5", "L5", "yyyy-MM-dd", True)))
    df = com_produto(com_ean_l4(df)).withColumn("cnpj_valido", F.expr(cnpj_ok("cnpj")))
    # Farmácia do Veeva pelo CNPJ
    far = (spark.read.table(f"{S}.farmacia").where("atual").groupBy("cnpj").agg(F.min("id_conta").alias("id_conta_farmacia"))
                .withColumnRenamed("cnpj", "_cnpj"))
    df = (df.join(F.broadcast(far), F.col("cnpj") == F.col("_cnpj"), "left").drop("_cnpj")
            .withColumn("farmacia_cadastrada", F.col("id_conta_farmacia").isNotNull()))
    # I3: arquivos com o mesmo SHA-256 (conferência da landing) são o mesmo conteúdo; vale o primeiro recebido
    land = (spark.read.table(f"{M}.landing_conferencia")
                 .withColumn("_r", F.row_number().over(W.partitionBy("arquivo").orderBy(F.col("data_conferencia").desc())))
                 .where("_r = 1").select(F.col("arquivo").alias("_arquivo"), "sha256_lido"))
    rec = (spark.read.table("recebimento_arquivo").groupBy("arquivo").agg(F.min("recebido_em").alias("_recebido"))
                .withColumnRenamed("arquivo", "_nome"))
    arqs = (df.select("_arquivo").distinct().join(land, "_arquivo", "left")
              .withColumn("_nome", F.regexp_extract("_arquivo", r"([^/]+)$", 1))
              .join(rec, "_nome", "left")
              .withColumn("_ordem", F.row_number().over(
                  W.partitionBy(F.coalesce("sha256_lido", "_arquivo")).orderBy(F.col("_recebido").asc_nulls_last(), "_arquivo")))
              .withColumn("arquivo_original", F.first("_arquivo").over(
                  W.partitionBy(F.coalesce("sha256_lido", "_arquivo")).orderBy(F.col("_recebido").asc_nulls_last(), "_arquivo")))
              .select(F.col("_arquivo").alias("_a"), (F.col("_ordem") > 1).alias("arquivo_duplicado"), "arquivo_original"))
    df = df.join(F.broadcast(arqs), F.col("_arquivo") == F.col("_a"), "left").drop("_a")
    return df.select("layout", "parceiro", "competencia", "competencia_arquivo", "codigo_loja", "cnpj", "id_conta_farmacia",
                     "ean", "codigo_produto_distribuidor", "codigo_produto", "inicio_periodo", "fim_periodo",
                     "unidades", "valor", "base_valor", "cnpj_valido", "farmacia_cadastrada",
                     F.coalesce("arquivo_duplicado", F.lit(False)).alias("arquivo_duplicado"), "arquivo_original",
                     "_arquivo", "_lote", "_ordem_lote")

def estoque_layout(tabela, layout):
    return stg(tabela).selectExpr(
        f"'{layout}' AS layout", f"regexp_extract(_arquivo, 'estoque_(DIST[0-9]{{2}})_', 1) AS parceiro",
        f"{d_iso('data_posicao')} AS data_posicao",
        f"date_format({d_iso('data_posicao')}, 'yyyyMM') AS competencia", f"{COMP_ARQ} AS competencia_arquivo",
        "centro_distribuicao",
        "CAST(NULL AS STRING) AS ean" if layout == "L4" else "ean",
        "codigo_produto_distribuidor" if layout == "L4" else "CAST(NULL AS STRING) AS codigo_produto_distribuidor",
        f"{inteiro('unidades_estoque')} AS unidades_estoque", "_arquivo", "_lote", "_ordem_lote")

@silver("estoque", "Estoque semanal dos distribuidores por CD e produto (L1 a L4); sem os 6 arquivos do DIST12 em quarentena", {
    "data_valida": ("data_posicao IS NOT NULL AND competencia = competencia_arquivo", "Data convertida e no mês do arquivo", None),
    "unidades_convertidas": ("unidades_estoque IS NOT NULL AND unidades_estoque >= 0", "Unidades convertidas e não negativas", None),
    "produto_identificado": ("codigo_produto IS NOT NULL", "EAN (ou código do distribuidor) com produto no SAP", None),
    "cd_do_parceiro": ("startswith(centro_distribuicao, parceiro)", "CD pertence ao distribuidor do arquivo", None)})
def estoque():
    df = (estoque_layout("dist_estoque_l1", "L1").unionByName(estoque_layout("dist_estoque_l2", "L2"))
          .unionByName(estoque_layout("dist_estoque_l3", "L3")).unionByName(estoque_layout("dist_estoque_l4", "L4")))
    return com_produto(com_ean_l4(df))

# COMMAND ----------

# DBTITLE 1,Bloco 5.2e - Auditorias de mercado: dispensação e prescrição
# Bloco 5.2e — Auditorias: auditoria_dispensacao e auditoria_prescricao (vírgula decimal)
# ============================================================
@silver("auditoria_dispensacao", "Auditoria de dispensação em farmácia (simula IQVIA PMB), projetada para o universo", {
    "competencia_valida": ("competencia = competencia_arquivo", "Competência igual à do arquivo", None),
    "valores_convertidos": ("unidades IS NOT NULL AND valor_consumidor IS NOT NULL", "Unidades e valor convertidos", None)})
def auditoria_dispensacao():
    return stg("auditoria_dispensacao").selectExpr(
        "competencia", f"{COMP_ARQ} AS competencia_arquivo", "regiao_auditoria", "atc2", "classe_terapeutica",
        "molecula", "laboratorio", "produto", "categoria", f"{inteiro('unidades')} AS unidades",
        f"{dec_br('valor_consumidor')} AS valor_consumidor", "_arquivo", "_lote", "_ordem_lote")

@silver("auditoria_prescricao", "Auditoria de receituário (simula Close-Up) por médico (CRM + UF)", {
    "competencia_valida": ("competencia = competencia_arquivo", "Competência igual à do arquivo", None),
    "receitas_convertidas": ("receitas IS NOT NULL", "Quantidade de receitas convertida", None),
    "medico_cadastrado": ("id_conta_medico IS NOT NULL", "CRM + UF existe no cadastro de médicos (Veeva)", None)})
def auditoria_prescricao():
    df = stg("auditoria_prescricao").selectExpr(
        "competencia", f"{COMP_ARQ} AS competencia_arquivo", "numero_crm", "uf_crm", "especialidade",
        "molecula", "laboratorio", "produto", f"{inteiro('receitas')} AS receitas", "_arquivo", "_lote", "_ordem_lote")
    med = (spark.read.table(f"{S}.de_para_medico").where("numero_crm IS NOT NULL")
                .groupBy("numero_crm", "uf_crm").agg(F.min("id_conta_principal").alias("id_conta_medico"))
                .withColumnRenamed("numero_crm", "_crm").withColumnRenamed("uf_crm", "_uf"))
    return (df.join(F.broadcast(med), (F.col("numero_crm") == F.col("_crm")) & (F.col("uf_crm") == F.col("_uf")), "left")
              .drop("_crm", "_uf"))

# COMMAND ----------

# DBTITLE 1,Bloco 5.2f - Veeva CRM: visitas, amostras, consentimento, campanhas e eventos
# Bloco 5.2f — Veeva CRM: crm_visita, crm_amostra, crm_consentimento, crm_campanha, crm_campanha_publico,
#               crm_campanha_atividade, crm_evento e crm_evento_participante
# ============================================================
@silver("crm_visita", "Visitas do Veeva (Call2_vod) a médicos e farmácias; observações guardadas como texto, sem alteração (S1)", {
    "data_valida": ("data_visita IS NOT NULL AND competencia = competencia_arquivo", "Data convertida e no mês do arquivo", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no cadastro de farmácias ou médicos", None),
    "conta_principal": ("NOT conta_duplicada", "Visita lançada na conta principal, e não na duplicada", "I5"),
    "setor_cadastrado": ("setor_cadastrado", "Setor existe (silver.territorio)", None),
    "usuario_cadastrado": ("usuario_cadastrado", "Usuário existe (silver.usuario_crm)", None)})
def crm_visita():
    df = stg("veeva_call2").selectExpr(
        "id_visita", "id_conta", f"{d_iso('data_visita')} AS data_visita", f"{ts('data_hora_visita')} AS data_hora_visita",
        f"date_format({d_iso('data_visita')}, 'yyyyMM') AS competencia", f"{COMP_ARQ} AS competencia_arquivo",
        "id_usuario", "setor", "status", "canal_visita", "tipo_visita", "produtos_apresentados", "observacoes",
        "resultado_visita_pdv", "try_cast(gerou_pedido AS BOOLEAN) AS gerou_pedido", "_arquivo", "_lote", "_ordem_lote")
    df = com_conta(df)
    df = marca(df, "setor", ref("territorio", "codigo_territorio"), "setor_cadastrado")
    return marca(df, "id_usuario", ref("usuario_crm", "id_usuario"), "usuario_cadastrado")

@silver("crm_amostra", "Amostras entregues nas visitas (Call2_Sample_vod)", {
    "quantidade_valida": ("quantidade IS NOT NULL AND quantidade > 0", "Quantidade convertida e positiva", None),
    "produto_crm_cadastrado": ("codigo_produto IS NOT NULL", "Produto de amostra existe (silver.produto_crm)", None),
    "visita_existe": ("visita_existe", "A visita da amostra existe (silver.crm_visita)", None),
    "conta_principal": ("NOT conta_duplicada", "Amostra lançada na conta principal, e não na duplicada", "I5")})
def crm_amostra():
    df = stg("veeva_call2_sample").selectExpr(
        "id", "id_visita", "id_conta", "id_produto_crm", f"{inteiro('quantidade')} AS quantidade", "lote",
        f"{d_iso('data_visita')} AS data_visita", f"date_format({d_iso('data_visita')}, 'yyyyMM') AS competencia",
        "_arquivo", "_lote", "_ordem_lote")
    df = com_conta(df)
    pc = F.broadcast(spark.read.table(f"{S}.produto_crm").select(F.col("id_produto_crm").alias("_p"), "codigo_produto"))
    df = df.join(pc, F.col("id_produto_crm") == F.col("_p"), "left").drop("_p")
    return marca(df, "id_visita", spark.read.table("crm_visita").select(F.col("id_visita").alias("_k")), "visita_existe", pequena=False)

@silver("crm_consentimento", "Consentimentos de contato por canal (Multichannel_Consent_vod); histórico de opt-in e opt-out", {
    "tipo_valido": ("tipo_consentimento IN ('Opt_In_vod', 'Opt_Out_vod')", "Opt-in ou opt-out", None),
    "data_valida": ("data_captura IS NOT NULL", "Data de captura convertida", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no cadastro de farmácias ou médicos", None)})
def crm_consentimento():
    df = stg("veeva_multichannel_consent").selectExpr(
        "id", "id_conta", "canal", "tipo_consentimento", "tipo_consentimento = 'Opt_In_vod' AS opt_in", "contato",
        f"{ts('data_captura')} AS data_captura", "_arquivo", "_lote", "_ordem_lote")
    return com_conta(df)

@silver("crm_campanha", "Campanhas do Veeva (Campaign_vod); vem completo em cada lote: vale o último", {
    "vigencia_valida": ("inicio IS NOT NULL AND fim >= inicio", "Início e fim coerentes", None)})
def crm_campanha():
    return ultimo_lote(stg("veeva_campaign")).selectExpr(
        "id_campanha", "nome_campanha", f"{d_iso('inicio')} AS inicio", f"{d_iso('fim')} AS fim", "canal", "publico",
        "classes_terapeuticas", "oferta", "status", "_arquivo", "_lote", "_ordem_lote")

@silver("crm_campanha_publico", "Público das campanhas (Campaign_Target_vod), com grupo de tratamento ou controle", {
    "grupo_valido": ("grupo IN ('Tratamento', 'Controle')", "Grupo Tratamento ou Controle", None),
    "campanha_cadastrada": ("campanha_cadastrada", "Campanha existe (silver.crm_campanha)", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no cadastro de farmácias ou médicos", None)})
def crm_campanha_publico():
    df = com_conta(stg("veeva_campaign_target").select("id", "id_campanha", "id_conta", "grupo", "_arquivo", "_lote", "_ordem_lote"))
    return marca(df, "id_campanha", spark.read.table("crm_campanha").select(F.col("id_campanha").alias("_k")), "campanha_cadastrada")

@silver("crm_campanha_atividade", "Eventos dos envios das campanhas (Multichannel_Activity_Line_vod)", {
    "evento_valido": ("evento IN ('Sent_vod', 'Delivered_vod', 'Read_vod', 'Opened_vod', 'Clicked_vod', 'Replied_vod')", "Evento conhecido", None),
    "data_valida": ("data_hora IS NOT NULL", "Data e hora convertidas", None),
    "campanha_cadastrada": ("campanha_cadastrada", "Campanha existe (silver.crm_campanha)", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no cadastro de farmácias ou médicos", None)})
def crm_campanha_atividade():
    df = stg("veeva_multichannel_activity_line").selectExpr(
        "id", "id_conta", "id_campanha", "canal", "evento", f"{ts('data_hora')} AS data_hora",
        f"date_format({ts('data_hora')}, 'yyyyMM') AS competencia", "_arquivo", "_lote", "_ordem_lote")
    df = com_conta(df)
    return marca(df, "id_campanha", spark.read.table("crm_campanha").select(F.col("id_campanha").alias("_k")), "campanha_cadastrada")

@silver("crm_evento", "Eventos científicos (Medical_Event_vod)", {
    "vigencia_valida": ("inicio IS NOT NULL AND fim >= inicio", "Início e fim coerentes", None)})
def crm_evento():
    return stg("veeva_medical_event").selectExpr(
        "id_evento", "nome_evento", f"{d_iso('inicio')} AS inicio", f"{d_iso('fim')} AS fim", "cidade", "uf",
        "tipo_evento", "especialidade", "_arquivo", "_lote", "_ordem_lote")

@silver("crm_evento_participante", "Participantes dos eventos científicos (Event_Attendee_vod)", {
    "status_valido": ("status IN ('Attended_vod', 'No_Show_vod', 'Invited_vod')", "Status conhecido", None),
    "evento_cadastrado": ("evento_cadastrado", "Evento existe (silver.crm_evento)", None),
    "conta_cadastrada": ("conta_cadastrada", "Conta existe no cadastro de farmácias ou médicos", None),
    "conta_principal": ("NOT conta_duplicada", "Participação lançada na conta principal", "I5")})
def crm_evento_participante():
    df = com_conta(stg("veeva_event_attendee").select("id", "id_evento", "id_conta", "status", "_arquivo", "_lote", "_ordem_lote"))
    return marca(df, "id_evento", spark.read.table("crm_evento").select(F.col("id_evento").alias("_k")), "evento_cadastrado")

# COMMAND ----------

# DBTITLE 1,Bloco 5.2g - Workday e relatórios gerenciais
# Bloco 5.2g — Workday (people_*) e relatórios gerenciais (relatorio_*)
# ============================================================
@silver("people_avaliacao", "Avaliações de desempenho do Workday (ciclos 2024 e 2025)", {
    "nota_valida": ("nota_codigo BETWEEN 1 AND 5", "Nota de 1 a 5", None),
    "colaborador_cadastrado": ("colaborador_cadastrado", "Colaborador existe (silver.colaborador)", None)})
def people_avaliacao():
    df = stg("workday_performance_review").selectExpr(
        "id_colaborador", "ciclo", "try_cast(substr(ciclo, 1, 4) AS INT) AS ano",
        "try_cast(substr(nota, 1, 1) AS INT) AS nota_codigo", "nota", "id_avaliador",
        f"{d_iso('data_conclusao')} AS data_conclusao", "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "id_colaborador", ref("colaborador", "id_colaborador"), "colaborador_cadastrado")

@silver("people_vaga", "Vagas do Workday (Job Requisitions); vem completo em cada lote: vale o último", {
    "datas_coerentes": ("data_abertura IS NOT NULL AND (data_preenchimento IS NULL OR data_preenchimento >= data_abertura)", "Abertura antes do preenchimento", None),
    "preenchida_completa": ("status <> 'Filled' OR (data_preenchimento IS NOT NULL AND id_contratado IS NOT NULL)", "Vaga preenchida tem data e contratado", None),
    "contratado_cadastrado": ("id_contratado IS NULL OR contratado_cadastrado", "Contratado existe (silver.colaborador)", None)})
def people_vaga():
    df = ultimo_lote(stg("workday_job_requisitions")).selectExpr(
        "id_vaga", "id_posicao", "organizacao", "cargo", "local", "motivo_abertura",
        f"{d_iso('data_abertura')} AS data_abertura", f"{d_iso('data_preenchimento')} AS data_preenchimento",
        "status", "id_contratado",
        f"datediff({d_iso('data_preenchimento')}, {d_iso('data_abertura')}) AS dias_para_preencher",
        "_arquivo", "_lote", "_ordem_lote")
    return marca(df, "id_contratado", ref("colaborador", "id_colaborador"), "contratado_cadastrado")

@silver("people_pesquisa_pergunta", "Perguntas da pesquisa de engajamento e escala de cada uma", {
    "escala_valida": ("nota_minima IS NOT NULL AND nota_maxima > nota_minima", "Escala convertida (mínimo e máximo)", None)})
def people_pesquisa_pergunta():
    return ultimo_lote(stg("workday_engagement_survey_questions")).selectExpr(
        "id_pergunta", "texto_pergunta", "escala",
        "try_cast(regexp_extract(escala, '^([0-9]+)-([0-9]+)', 1) AS INT) AS nota_minima",
        "try_cast(regexp_extract(escala, '^([0-9]+)-([0-9]+)', 2) AS INT) AS nota_maxima",
        "_arquivo", "_lote", "_ordem_lote")

@silver("people_pesquisa_resposta", "Respostas da pesquisa de engajamento (abr/2026); dado pessoal: exibir só em grupos com 5 ou mais respostas", {
    "data_valida": ("data_resposta IS NOT NULL", "Data convertida", None),
    "pergunta_cadastrada": ("nota_maxima IS NOT NULL", "Pergunta existe (silver.people_pesquisa_pergunta)", None),
    "nota_na_escala": ("nota BETWEEN nota_minima AND nota_maxima", "Nota dentro da escala da pergunta", None),
    "colaborador_cadastrado": ("colaborador_cadastrado", "Colaborador existe (silver.colaborador)", None)})
def people_pesquisa_resposta():
    df = stg("workday_engagement_survey").selectExpr(
        "id_resposta", "id_colaborador", "pesquisa", f"{d_iso('data_resposta')} AS data_resposta", "id_pergunta",
        "try_cast(nota AS INT) AS nota", "_arquivo", "_lote", "_ordem_lote")
    pg = F.broadcast(spark.read.table("people_pesquisa_pergunta")
                          .select(F.col("id_pergunta").alias("_q"), "nota_minima", "nota_maxima"))
    df = df.join(pg, F.col("id_pergunta") == F.col("_q"), "left").drop("_q")
    return marca(df, "id_colaborador", ref("colaborador", "id_colaborador"), "colaborador_cadastrado")

@silver("relatorio_comercial", "Relatório comercial mensal que a diretoria vê (regional x canal x categoria)", {
    "competencia_valida": ("competencia = competencia_arquivo", "Competência igual à do arquivo", None),
    "valores_convertidos": ("receita_bruta IS NOT NULL AND descontos IS NOT NULL AND devolucoes IS NOT NULL "
                            "AND receita_liquida IS NOT NULL AND unidades IS NOT NULL", "Valores convertidos", None),
    "liquida_confere": ("abs(receita_bruta - descontos - devolucoes - receita_liquida) <= 0.01", "Líquida = bruta - descontos - devoluções", None)})
def relatorio_comercial():
    return stg("relatorio_comercial").selectExpr(
        "date_format(try_to_timestamp(competencia, 'MM/yyyy'), 'yyyyMM') AS competencia", f"{COMP_ARQ} AS competencia_arquivo",
        "regional", "canal", "categoria",
        f"{dec_br('receita_bruta')} AS receita_bruta", f"{dec_br('descontos')} AS descontos",
        f"{dec_br('devolucoes')} AS devolucoes", f"{dec_br('receita_liquida')} AS receita_liquida",
        f"{inteiro('unidades')} AS unidades", "_arquivo", "_lote", "_ordem_lote")

@silver("relatorio_headcount", "Headcount mensal reportado pelo RH (regional x cargo)", {
    "competencia_valida": ("competencia = competencia_arquivo", "Competência igual à do arquivo", None),
    "headcount_convertido": ("headcount IS NOT NULL AND headcount >= 0", "Headcount convertido e não negativo", None)})
def relatorio_headcount():
    return stg("relatorio_headcount_reportado").selectExpr(
        "date_format(try_to_timestamp(competencia, 'MM/yyyy'), 'yyyyMM') AS competencia", f"{COMP_ARQ} AS competencia_arquivo",
        "regional", "cargo", f"{inteiro('headcount')} AS headcount", "_arquivo", "_lote", "_ordem_lote")

# COMMAND ----------

# DBTITLE 1,Bloco 5.2h - Catálogo das regras (meta.dq_regra)
# Bloco 5.2h — Catálogo das regras de qualidade (meta.dq_regra), lido pelo notebook no Bloco 5.4
# ============================================================
LINHAS_REGRA = [(t, r, e, d, g) for t, regras in REGRAS.items() for r, (e, d, g) in regras.items()]

@MV(name=f"{M}.dq_regra", comment="Regras de qualidade da silver de fatos (Lab 5): tabela, regra, expressão, descrição e código do gabarito")
def dq_regra():
    return spark.createDataFrame(LINHAS_REGRA, "tabela STRING, regra STRING, expressao STRING, descricao STRING, codigo_gabarito STRING")
