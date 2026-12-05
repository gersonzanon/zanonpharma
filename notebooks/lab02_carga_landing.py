# Databricks notebook source
# MAGIC %md
# MAGIC # Lab 02 · Carga da landing (ZanonPharma) — versão 2
# MAGIC Os zips enviados ao volume `landing.zips` passam por um **quality gate**, são extraídos para `landing.arquivos` e cada arquivo é conferido com o `manifesto_arquivos.csv` (linhas, bytes e SHA-256). O resultado de cada execução fica guardado em `meta.landing_conferencia`, identificado por `id_execucao`.
# MAGIC Rode uma célula por vez e mande o print do resultado de cada bloco.
# MAGIC
# MAGIC | Bloco | Pergunta |
# MAGIC |---|---|
# MAGIC | 2.1 | Quality gate: zips íntegros, manifesto presente, caminhos seguros, nenhum caminho repetido entre zips e nenhum arquivo estranho na landing? Se não, a execução **para aqui**. |
# MAGIC | 2.2 | Todos os arquivos foram extraídos para `landing.arquivos`? |
# MAGIC | 2.3 | Cada arquivo extraído é igual ao manifesto? O resultado é acrescentado em `meta.landing_conferencia` com o `id_execucao`. |
# MAGIC | 2.3 Resumo | Resumo da execução, histórico e checkpoint final (a célula falha se o checkpoint for NOK). |
# MAGIC
# MAGIC **Novidades da versão 2:** quality gate com parada (fail-fast) · validação dos caminhos dentro dos zips (Zip Slip) · duplicidade checada antes da extração · leitura em blocos (streaming) · erro de leitura vira status `ERRO_LEITURA` sem derrubar a conferência · histórico das execuções por `id_execucao`.
# MAGIC
# MAGIC Linguagem: Python · Compute: Serverless · Tabelas sempre com o nome completo `zanonpharma.`

# COMMAND ----------

# DBTITLE 1,Bloco 2.1 - Quality gate: zips, manifesto, caminhos e duplicidade
# ============================================================
# Bloco 2.1 — Quality gate: zips, manifesto, caminhos e duplicidade
# ============================================================
import os, zipfile, csv, uuid
from datetime import datetime, timezone, timedelta

# Parâmetros (no Lab 33 viram parâmetros do Job)
ZIPS          = "/Volumes/zanonpharma/landing/zips"
DESTINO       = "/Volumes/zanonpharma/landing/arquivos"
MANIFESTO     = f"{ZIPS}/manifesto_arquivos.csv"
TABELA        = "zanonpharma.meta.landing_conferencia"
PARALELO_ZIPS = 8     # zips extraídos ao mesmo tempo
PARALELO_ARQ  = 16    # arquivos conferidos ao mesmo tempo

ID_EXECUCAO = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
print("id_execucao:", ID_EXECUCAO)

def fmt(n):
    """Número no padrão brasileiro (1.234.567)."""
    return f"{n:,}".replace(",", ".")

def caminho_seguro(nome):
    """Aceita só caminhos relativos que ficam dentro de DESTINO (proteção contra Zip Slip)."""
    if not nome or nome.startswith(("/", "\\")) or "\\" in nome or ":" in nome:
        return False
    if any(parte in ("", ".", "..") for parte in nome.rstrip("/").split("/")):
        return False
    alvo = os.path.normpath(os.path.join(DESTINO, nome))     # verificação só no texto do caminho, sem acessar o volume
    return alvo.startswith(os.path.normpath(DESTINO) + "/")

problemas = []          # tudo que impede a carga
conteudo  = {}          # zip -> lista de arquivos (sem entradas de pasta)
origem    = {}          # arquivo -> zip de origem
total_bytes = 0

# 1) Zips: tamanho e integridade (CRC)
zips = sorted(f for f in os.listdir(ZIPS) if f.lower().endswith(".zip"))
for f in zips:
    b = os.path.getsize(f"{ZIPS}/{f}")
    total_bytes += b
    try:
        with zipfile.ZipFile(f"{ZIPS}/{f}") as z:
            ruim = z.testzip()                      # lê o zip inteiro e confere o CRC de cada arquivo
            nomes = [n for n in z.namelist() if not n.endswith("/")]
    except Exception as e:                          # zip truncado ou com dados corrompidos
        ruim, nomes = f"zip ilegível: {type(e).__name__}", []
    if ruim:
        problemas.append(f"ZIP CORROMPIDO: {f} ({ruim})")
    conteudo[f] = nomes
    print(f"{f:<48} {fmt(b):>12} bytes  {'CORROMPIDO' if ruim else 'ok'}")

# 2) Caminhos seguros e 3) mesmo caminho em mais de um zip (política: rejeitar a carga)
for f, nomes in conteudo.items():
    for n in nomes:
        if not caminho_seguro(n):
            problemas.append(f"CAMINHO INSEGURO: {n} (em {f})")
        elif n in origem:
            problemas.append(f"CAMINHO REPETIDO: {n} (em {origem[n]} e {f})")
        else:
            origem[n] = f

# 4) Manifesto presente e com as colunas esperadas
manifesto = {}
if not os.path.exists(MANIFESTO):
    problemas.append("MANIFESTO AUSENTE: " + MANIFESTO)
else:
    with open(MANIFESTO, encoding="utf-8", newline="") as fh:
        leitor = csv.DictReader(fh)
        faltam = {"arquivo", "sistema", "lote", "linhas", "bytes", "sha256"} - set(leitor.fieldnames or [])
        if faltam:
            problemas.append(f"MANIFESTO SEM AS COLUNAS: {sorted(faltam)}")
        else:
            manifesto = {r["arquivo"]: r for r in leitor}

# 5) Nada estranho na landing: só pode haver arquivos que vieram dos zips (em 30/11 havia uma cópia do manifesto)
estranhos = []
if os.path.exists(DESTINO):
    for raiz, _, arquivos in os.walk(DESTINO):
        for a in arquivos:
            rel = os.path.relpath(os.path.join(raiz, a), DESTINO).replace(os.sep, "/")
            if rel not in origem:
                estranhos.append(rel)
problemas += [f"ARQUIVO ESTRANHO NA LANDING: {a}" for a in sorted(estranhos)]

print()
print(f"Zips no volume: {len(zips)} | bytes: {fmt(total_bytes)} | arquivos nos zips: {fmt(len(origem))}")
print(f"Manifesto no volume: {os.path.exists(MANIFESTO)} | arquivos no manifesto: {fmt(len(manifesto))}")
print(f"Problemas encontrados: {len(problemas)}")
for p in problemas[:50]:
    print("  -", p)
if problemas:
    raise RuntimeError(f"QUALITY GATE NOK: {len(problemas)} problema(s). A extração não foi feita; corrija e rode de novo.")
print("QUALITY GATE OK")

# COMMAND ----------

# DBTITLE 1,Bloco 2.2 - Extração dos zips para landing.arquivos
# ============================================================
# Bloco 2.2 — Extração dos zips para landing.arquivos
# ============================================================
import time, shutil
from concurrent.futures import ThreadPoolExecutor

t0 = time.time()

# 1) Pastas criadas antes, em sequência (extraindo em paralelo, dois zips do mesmo
#    sistema criavam a mesma pasta ao mesmo tempo -> FileExistsError na 1ª execução de 30/11)
pastas = sorted({os.path.dirname(n) for n in origem})
for p in pastas:
    os.makedirs(os.path.join(DESTINO, p), exist_ok=True)
print(f"Pastas de destino: {len(pastas)}")

# 2) Extração arquivo a arquivo, em blocos de 1 MB, só para os caminhos validados no Bloco 2.1
def extrair(nome_zip):
    with zipfile.ZipFile(f"{ZIPS}/{nome_zip}") as z:
        for n in conteudo[nome_zip]:
            with z.open(n) as src, open(os.path.join(DESTINO, n), "wb") as dst:
                shutil.copyfileobj(src, dst, 1024 * 1024)
    return nome_zip, len(conteudo[nome_zip])

with ThreadPoolExecutor(max_workers=PARALELO_ZIPS) as ex:
    for nome_zip, qtd in ex.map(extrair, zips):
        print(f"{nome_zip:<48} {fmt(qtd):>6} arquivos")

# 3) Contagem do que está de fato gravado no volume (não só do que estava nos zips)
no_volume = []
for raiz, _, arquivos in os.walk(DESTINO):
    for a in arquivos:
        no_volume.append(os.path.relpath(os.path.join(raiz, a), DESTINO).replace(os.sep, "/"))

print()
print(f"Arquivos nos zips: {fmt(len(origem))}")
print(f"Arquivos extraídos em {DESTINO}: {fmt(len(no_volume))}")
print(f"Arquivos a mais no volume: {sorted(set(no_volume) - set(origem))}")
print(f"Tempo: {time.time() - t0:.0f} s")

# COMMAND ----------

# DBTITLE 1,Bloco 2.3 - Conferência com o manifesto (acrescentada em meta.landing_conferencia)
# ============================================================
# Bloco 2.3 — Conferência com o manifesto (acrescentada em meta.landing_conferencia)
# ============================================================
import io, hashlib
from pyspark.sql import types as T, functions as F

class LeitorComHash(io.RawIOBase):
    """Lê o arquivo em blocos e, no caminho, calcula o SHA-256 e conta os bytes (sem carregar tudo na memória)."""
    def __init__(self, fh):
        self.fh, self.sha, self.bytes = fh, hashlib.sha256(), 0
    def readable(self):
        return True
    def readinto(self, buf):
        n = self.fh.readinto(buf)
        if n:
            self.sha.update(memoryview(buf)[:n])
            self.bytes += n
        return n

def ler(arquivo):
    """Devolve (arquivo, bytes, sha256, linhas de dados sem o cabeçalho, erro)."""
    try:
        with open(f"{DESTINO}/{arquivo}", "rb") as fh:
            bruto = LeitorComHash(fh)
            texto = io.TextIOWrapper(io.BufferedReader(bruto, 1024 * 1024), encoding="utf-8", errors="replace", newline="")
            cabecalho = texto.readline()
            sep = ";" if cabecalho.count(";") > cabecalho.count(",") else ","   # o DIST12 muda para ; (I2)
            registros = sum(1 for _ in csv.reader(texto, delimiter=sep))
            texto.read()                                                     # garante que o hash cobriu o arquivo todo
            return arquivo, bruto.bytes, bruto.sha.hexdigest(), registros, None
    except Exception as e:                                                   # um arquivo ruim não derruba os outros
        return arquivo, None, None, None, f"{type(e).__name__}: {e}"[:500]

t0 = time.time()
with ThreadPoolExecutor(max_workers=PARALELO_ARQ) as ex:
    lidos = {r[0]: r[1:] for r in ex.map(ler, no_volume)}

# Comparação arquivo a arquivo
linhas = []
for arquivo in sorted(set(manifesto) | set(lidos)):
    m, l = manifesto.get(arquivo), lidos.get(arquivo)
    if m is None:
        status = "SOBRANDO"
    elif l is None:
        status = "FALTANDO"
    elif l[3]:
        status = "ERRO_LEITURA"
    else:
        dif = [nome for nome, a, b in (("linhas", int(m["linhas"]), l[2]),
                                      ("bytes", int(m["bytes"]), l[0]),
                                      ("sha256", m["sha256"], l[1])) if a != b]
        status = "OK" if not dif else "DIVERGENTE: " + ", ".join(dif)
    linhas.append((ID_EXECUCAO, arquivo,
                   m["sistema"] if m else None, m["lote"] if m else None, origem.get(arquivo),
                   int(m["linhas"]) if m else None, l[2] if l else None,
                   int(m["bytes"]) if m else None, l[0] if l else None,
                   m["sha256"] if m else None, l[1] if l else None,
                   status, l[3] if l else None))

schema = T.StructType([
    T.StructField("id_execucao", T.StringType()), T.StructField("arquivo", T.StringType()),
    T.StructField("sistema", T.StringType()), T.StructField("lote", T.StringType()),
    T.StructField("zip_origem", T.StringType()),
    T.StructField("linhas_manifesto", T.LongType()), T.StructField("linhas_lidas", T.LongType()),
    T.StructField("bytes_manifesto", T.LongType()), T.StructField("bytes_lidos", T.LongType()),
    T.StructField("sha256_manifesto", T.StringType()), T.StructField("sha256_lido", T.StringType()),
    T.StructField("status", T.StringType()), T.StructField("erro", T.StringType())])

# Histórico: a execução da versão 1 (sem id_execucao) recebe um id a partir da data da conferência
if spark.catalog.tableExists(TABELA) and "id_execucao" not in spark.table(TABELA).columns:
    spark.sql(f"ALTER TABLE {TABELA} ADD COLUMNS (id_execucao STRING, erro STRING)")
    spark.sql(f"""UPDATE {TABELA}
                  SET id_execucao = concat('v1_', date_format(data_conferencia, 'yyyyMMdd_HHmmss'))
                  WHERE id_execucao IS NULL""")

(spark.createDataFrame(linhas, schema)
     .withColumn("data_conferencia", F.current_timestamp())
     .write.mode("append").option("mergeSchema", "true")
     .saveAsTable(TABELA))

# Resumo
cont = {}
for r in linhas:
    chave = r[11].split(":")[0]
    cont[chave] = cont.get(chave, 0) + 1
linhas_man = sum(int(m["linhas"]) for m in manifesto.values())
linhas_lid = sum(v[2] for v in lidos.values() if v[2] is not None)
CHECKPOINT_OK = cont.get("OK", 0) == len(manifesto) == len(lidos)
print(f"id_execucao: {ID_EXECUCAO}")
print(f"Arquivos no manifesto: {fmt(len(manifesto))} | lidos no volume: {fmt(len(lidos))}")
print(f"OK: {fmt(cont.get('OK', 0))} | faltando: {cont.get('FALTANDO', 0)} | sobrando: {cont.get('SOBRANDO', 0)} | "
      f"divergentes: {cont.get('DIVERGENTE', 0)} | erro de leitura: {cont.get('ERRO_LEITURA', 0)}")
print(f"Linhas de dados: manifesto {fmt(linhas_man)} | lidas {fmt(linhas_lid)}")
print(f"Tempo: {time.time() - t0:.0f} s")
print()
print("CHECKPOINT OK" if CHECKPOINT_OK else "CHECKPOINT NOK: veja a célula seguinte")

# COMMAND ----------

# DBTITLE 1,Bloco 2.3 - Resumo, histórico e checkpoint final
# ============================================================
# Bloco 2.3 — Resumo, histórico e checkpoint final
# ============================================================
# 1) Esta execução, por lote e sistema
display(spark.sql(f"""
    SELECT lote, sistema,
           COUNT(*)                                   AS arquivos,
           SUM(CASE WHEN status = 'OK' THEN 1 END)    AS ok,
           SUM(linhas_manifesto)                      AS linhas_manifesto,
           SUM(linhas_lidas)                          AS linhas_lidas
    FROM {TABELA}
    WHERE id_execucao = '{ID_EXECUCAO}'
    GROUP BY lote, sistema
    ORDER BY lote, sistema"""))

# 2) Arquivos com problema nesta execução (deve vir vazia)
display(spark.sql(f"""
    SELECT arquivo, zip_origem, status, erro, linhas_manifesto, linhas_lidas, bytes_manifesto, bytes_lidos
    FROM {TABELA}
    WHERE id_execucao = '{ID_EXECUCAO}' AND status <> 'OK'
    ORDER BY arquivo"""))

# 3) Histórico das execuções
display(spark.sql(f"""
    SELECT id_execucao,
           MIN(data_conferencia)                      AS data_conferencia,
           COUNT(*)                                   AS arquivos,
           SUM(CASE WHEN status = 'OK' THEN 1 END)    AS ok,
           SUM(linhas_lidas)                          AS linhas_lidas
    FROM {TABELA}
    GROUP BY id_execucao
    ORDER BY data_conferencia"""))

# 4) Checkpoint final: num Job (Lab 33), a falha interrompe o fluxo antes da bronze
if not CHECKPOINT_OK:
    raise RuntimeError(f"CHECKPOINT NOK na execução {ID_EXECUCAO}: veja os arquivos com problema acima.")
print(f"CHECKPOINT OK · execução {ID_EXECUCAO}")
