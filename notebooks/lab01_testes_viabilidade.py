# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 01 · Blocos 1.2 a 1.5 — Testes de viabilidade no Databricks Free
# MAGIC Cada bloco responde uma pergunta: **o Free Edition aguenta o que o projeto precisa?**
# MAGIC Rode uma célula por vez e anote o resultado mostrado no fim de cada uma.
# MAGIC
# MAGIC | Bloco | Pergunta |
# MAGIC |---|---|
# MAGIC | 1.2 | Ambiente: versões de Spark e Python |
# MAGIC | 1.3 | Capacidade: 5 milhões de linhas (o tamanho do sell out) gravam e agregam em quanto tempo? |
# MAGIC | 1.4 | Zips: um zip enviado ao Volume é extraído por Python? (base do Lab 2) |
# MAGIC | 1.5 | IA e MLflow: quais modelos estão disponíveis, o `ai_query` responde, a internet de saída chega a serviços externos e o MLflow registra? |
# MAGIC
# MAGIC Linguagem: Python · Compute: Serverless

# COMMAND ----------

# DBTITLE 1,Bloco 1.2 - Ambiente
import sys, platform
print("Spark  :", spark.version)
print("Python :", sys.version.split()[0])
print("Usuário:", spark.sql("SELECT current_user()").first()[0])
print("Catálogo atual:", spark.sql("SELECT current_catalog()").first()[0])

# COMMAND ----------

# DBTITLE 1,Bloco 1.3 - Capacidade (5 milhões de linhas, parecido com o sell out)
import time
from pyspark.sql import functions as F

t0 = time.time()
df = (spark.range(5_000_000)
      .withColumn("pdv", (F.col("id") % 8000).cast("int"))
      .withColumn("sku", (F.col("id") % 155).cast("int"))
      .withColumn("mes", F.expr("add_months(date'2024-01-01', cast(floor(id / 8000) % 36 as int))"))
      .withColumn("regional", F.element_at(F.array(*[F.lit(r) for r in ["SP Capital", "SP Interior", "Sudeste", "Sul", "Centro-Oeste e Norte", "Nordeste"]]),
                                           (F.col("pdv") % 6 + 1).cast("int")))
      .withColumn("unidades", (F.rand(2026) * 120).cast("int"))
      .withColumn("receita", F.round(F.col("unidades") * (8 + F.rand(7) * 60), 2)))
df.write.mode("overwrite").saveAsTable("zanonpharma.meta.teste_capacidade")
t1 = time.time()
n = spark.table("zanonpharma.meta.teste_capacidade").count()
agg = (spark.table("zanonpharma.meta.teste_capacidade")
       .groupBy("regional", "mes").agg(F.sum("receita").alias("receita"), F.sum("unidades").alias("unidades")))
agg.write.mode("overwrite").saveAsTable("zanonpharma.meta.teste_vendas")
t2 = time.time()
tam = spark.sql("DESCRIBE DETAIL zanonpharma.meta.teste_capacidade").select("sizeInBytes", "numFiles").first()
print(f"Linhas gravadas        : {n:,}")
print(f"Gravação (5 mi linhas) : {t1 - t0:.0f} s")
print(f"Agregação e gravação   : {t2 - t1:.0f} s")
print(f"Tamanho em Delta       : {tam.sizeInBytes / 1e6:.0f} MB em {tam.numFiles} arquivo(s)")
print("Linhas em teste_vendas:", spark.table("zanonpharma.meta.teste_vendas").count(), "(esperado: 216 = 6 regionais x 36 meses)")

# COMMAND ----------

# DBTITLE 1,Bloco 1.4 - Extração de zip no Volume (antes: subir dados_carga_inicial_regras_01.zip para landing/zips)
import zipfile, os, hashlib
origem = "/Volumes/zanonpharma/landing/zips/dados_carga_inicial_regras_01.zip"
destino = "/Volumes/zanonpharma/meta/testes/extracao"
with zipfile.ZipFile(origem) as z:
    nomes = z.namelist()
    z.extractall(destino)
print("Arquivos no zip:", len(nomes))
for nome in nomes:
    p = os.path.join(destino, nome)
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    print(f"  {nome}  {os.path.getsize(p):>8} bytes  sha256 {h[:12]}...")
# Conferência: os 3 arquivos de regras e os hashes devem bater com meta/manifesto_arquivos.csv:
#   dados/carga_inicial/regras/concorrentes.csv, de_para_ean_distribuidor.csv, mix_minimo.csv

# COMMAND ----------

# DBTITLE 1,Bloco 1.5a - Modelos de IA disponíveis no workspace
from databricks.sdk import WorkspaceClient
w = WorkspaceClient()
eps = [(e.name, (e.state.ready.value if e.state and e.state.ready else "?")) for e in w.serving_endpoints.list()]
for nome, estado in sorted(eps): print(f"{estado:10} {nome}")
print("Total de endpoints:", len(eps))

# COMMAND ----------

# DBTITLE 1,Bloco 1.5b - ai_query: troque o nome do endpoint por um da lista acima (preferir modelos de chat grandes)
ENDPOINT = "databricks-meta-llama-3-3-70b-instruct"   # <- ajuste conforme a lista do Bloco 1.5a
t0 = time.time()
r = spark.sql(f"""
  SELECT ai_query('{ENDPOINT}',
         'Você é um analista comercial. Em uma frase, explique o que é sell out na indústria farmacêutica.') AS resposta
""").first().resposta
print(f"Endpoint: {ENDPOINT}  |  tempo: {time.time() - t0:.1f} s")
print(r)

# COMMAND ----------

# DBTITLE 1,Bloco 1.5c - Saída em JSON (formato que os agentes vão usar)
r = spark.sql(f"""
  SELECT ai_query('{ENDPOINT}',
         'Classifique a causa: "o distribuidor DIST07 enviou o arquivo 12 dias depois do prazo". Responda só o JSON pedido.',
         responseFormat => '{{"type":"json_schema","json_schema":{{"name":"causa","schema":{{"type":"object","properties":{{"categoria":{{"type":"string"}},"explicacao":{{"type":"string"}}}},"required":["categoria","explicacao"]}},"strict":true}}}}'
  ) AS resposta
""").first().resposta
print(r)

# COMMAND ----------

# DBTITLE 1,Bloco 1.5d - Internet de saída (sem chave: só verifica se o serviço externo é alcançável)
import urllib.request, urllib.error
for url in ["https://api.openai.com/v1/models", "https://pypi.org/simple/dbt-databricks/"]:
    try:
        urllib.request.urlopen(url, timeout=10); print("ALCANÇÁVEL (200)  ", url)
    except urllib.error.HTTPError as e:
        print(f"ALCANÇÁVEL (HTTP {e.code})", url, "-> o serviço respondeu; faltaria só a chave")
    except Exception as e:
        print("BLOQUEADO          ", url, "->", type(e).__name__)

# COMMAND ----------

# DBTITLE 1,Bloco 1.5e - MLflow registra um experimento
import mlflow
usuario = spark.sql("SELECT current_user()").first()[0]
mlflow.set_experiment(f"/Users/{usuario}/zanonpharma_lab01_teste")
with mlflow.start_run(run_name="teste_viabilidade") as run:
    mlflow.log_param("lab", "01")
    mlflow.log_metric("linhas_teste_capacidade", n)
print("Run registrada:", run.info.run_id, "-> conferir em Experiments")
