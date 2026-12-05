# -*- coding: utf-8 -*-
"""ZanonPharma - gera todos os dados sinteticos do projeto (seed fixa 2026).

Uso:  python gerar_dados.py <pasta_de_saida>
      (padrao: pasta 'saida' ao lado deste script)

Etapas (cada uma grava um cache para a seguinte):
  1. cache_p2.py   cadastros, Workday e Veeva (p1_base, p2_people_crm, p2b_saidas, p2c_atividades)
  2. cache_p3.py   prescricao, sell out, estoque e sell in SAP (p3a_mercado, p3b_sellout, p3c_sap)
  3. p4_escrita.py contabilidade, verbas, BPC (p3d_fpa) e gravacao dos CSVs por sistema e lote
  4. p5_controle.py gabarito, dicionario de dados e manifesto

Requisitos: Python 3.11+ com pandas e numpy. Tempo aproximado: 10 minutos. Saida: cerca de 1,2 GB.
"""
import os, sys, subprocess, time

AQUI = os.path.dirname(os.path.abspath(__file__))
saida = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(AQUI, "saida")
os.makedirs(saida, exist_ok=True)
env = dict(os.environ, PYTHONHASHSEED="0", ZP_OUT=saida, ZP_DEST2=os.path.join(saida, "cache_p2.pkl"), ZP_DEST3=os.path.join(saida, "cache_p3.pkl"),
           ZP_CACHE=os.path.join(saida, "cache_p2.pkl"), ZP_CACHE3=os.path.join(saida, "cache_p3.pkl"))
etapas = [("cache_p2.py", {"ZP_CACHE": ""}), ("cache_p3.py", {"ZP_CACHE3": ""}), ("p4_escrita.py", {}), ("p5_controle.py", {})]
for script, extra in etapas:
    t = time.time(); e = dict(env)
    if script == "cache_p2.py": e.pop("ZP_CACHE"); e.pop("ZP_CACHE3")
    if script == "cache_p3.py": e.pop("ZP_CACHE3")
    print(f"== {script}", flush=True)
    subprocess.run([sys.executable, os.path.join(AQUI, script)], cwd=AQUI, env=e, check=True)
    print(f"   {time.time() - t:.0f}s", flush=True)
for f in ("cache_p2.pkl", "cache_p3.pkl", "manifesto_parcial.pkl"):
    p = os.path.join(saida, f)
    if os.path.exists(p): os.remove(p)
print("Dados gerados em", saida)
