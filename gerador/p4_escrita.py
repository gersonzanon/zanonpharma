# -*- coding: utf-8 -*-
"""Parte 4: grava os CSVs no layout de cada sistema de origem, por lote, com manifesto."""
import sys, os, hashlib, time
from p3d_fpa import *

SNAPS = [pd.Timestamp("2026-09-30"), pd.Timestamp("2026-10-31"), pd.Timestamp("2026-11-30"), pd.Timestamp("2026-12-31")]
JOB = {"Propagandista Vendedor": ("Vendas - Força de Campo", "Propagandista Vendedor"),
       "Representante de Trade": ("Vendas - Trade Marketing", "Representante de Trade"),
       "Gerente Distrital": ("Vendas - Gestão", "Gerente Distrital de Vendas"),
       "Gerente Regional de Vendas": ("Vendas - Gestão", "Gerente Regional de Vendas"),
       "Key Account Manager": ("Vendas - Key Accounts", "Key Account Manager"),
       "Diretor Comercial": ("Vendas - Gestão", "Diretor Comercial")}
POSR = POS.set_index("pos")
OUT = os.environ.get("ZP_OUT", "/home/claude/out")
MANIF = []
def W(df, sistema, nome, lote, sep=",", decimal=".", obs=""):
    pasta = os.path.join(OUT, "dados", lote, sistema); os.makedirs(pasta, exist_ok=True)
    caminho = os.path.join(pasta, nome)
    df.to_csv(caminho, index=False, sep=sep, decimal=decimal, encoding="utf-8", lineterminator="\n")
    MANIF.append(dict(arquivo=os.path.relpath(caminho, OUT).replace(os.sep, "/"), sistema=sistema, lote=lote, linhas=len(df), obs=obs))
def lote_mi(mi): return lote_de(MESES[mi])
def ymd(s): return pd.to_datetime(s).dt.strftime("%Y%m%d")
def pad(x, n): return pd.Series(x).astype(str).str.zfill(n).values
SNAP_LOTE = {SNAPS[0]: "carga_inicial", SNAPS[1]: "lotes/2026-10", SNAPS[2]: "lotes/2026-11", SNAPS[3]: "lotes/2026-12"}
t0 = time.time()
def log(x): print(f"[{time.time() - t0:6.0f}s] {x}", flush=True)

# ================================================================ SAP
def sap():
    mat = pd.DataFrame(dict(MATNR=PI.MATNR, MAKTX=PI.descricao.str[:40], ZZDESCRICAO_LONGA=PI.descricao, EAN11=PI.EAN11, MTART="FERT",
                            MATKL=PI.MATKL, KONDM=PI.categoria, MEINS="CX", ZZMOLECULA=PI.molecula, ZZCONCENTRACAO=PI.concentracao,
                            ZZFORMA=PI.forma, ZZQTD_EMB=PI.qtd_emb, ZZCATEG_REG=PI.categoria.map(CAT_NOME),
                            ZZCLASSE_TERAP=PI.classe.map(CLASSES), ZZATC2=PI.atc2, ZZNOME_COMERCIAL=PI.nome_comercial,
                            ZZDT_LANC=[p.start_time.strftime("%Y%m%d") for p in PI.lancamento], ERSDA="20150105"))
    W(mat, "sap", "sap_material.csv", "carga_inicial")
    # condicoes de preco
    vig = [("20240101", "20240331", 0), ("20240401", "20250331", 3), ("20250401", "20260331", 15), ("20260401", "99991231", 27)]
    rows = []
    for a, b, mi in vig:
        pf = PF[:, mi]
        for s in range(NP):
            rows.append(("ZPF", PI.MATNR[s], "", "", round(pf[s], 2), "BRL", 1, "CX", a, b))
            rows.append(("ZPMC", PI.MATNR[s], "", "", round(pf[s] * 1.3483, 2), "BRL", 1, "CX", a, b))
    for z in ZDES.itertuples():
        rows.append(("ZDES", "", z.KUNNR, z.KONDM, z.KBETR, "%", "", "", z.DATAB, z.DATBI))
    W(pd.DataFrame(rows, columns=["KSCHL", "MATNR", "KUNNR", "KONDM", "KBETR", "KONWA", "KPEIN", "KMEIN", "DATAB", "DATBI"]),
      "sap", "sap_condicoes_preco.csv", "carga_inicial")
    cid = CID.set_index("cid_id")
    cli = pd.DataFrame(dict(KUNNR=CLI.KUNNR, NAME1=CLI.nome, STCD1=CLI.STCD1, ORT01=CLI.cid_id.map(cid.cidade), REGIO=CLI.cid_id.map(cid.uf),
                            LAND1="BR", KTOKD="ZCLI", KDGRP=CLI.KDGRP, VKORG="ZP01", VTWEG=CLI.VTWEG, SPART="10",
                            VKBUR=CLI.regional, ZZCOD_PARCEIRO=CLI.codigo, ZTERM=np.where(CLI.canal == "Institucional", "Z060", "Z030"),
                            ERDAT="20120315", AEDAT=""))
    W(cli, "sap", "sap_cliente.csv", "carga_inicial")
    delta = cli[cli.ZZCOD_PARCEIRO.isin(["DIST12", "REDE10"])].copy()
    delta["ORT01"] = ["Taubaté", "Sorocaba"]; delta["AEDAT"] = "20261109"
    W(delta, "sap", "sap_cliente.csv", "lotes/2026-11", obs="Alteração de cadastro (cidade) de 2 clientes")
    # plano de contas e centros de custo
    W(pd.DataFrame(dict(KTOPL="ZPCA", SAKNR=list(CONTAS), TXT50=list(CONTAS.values()))), "sap", "sap_plano_contas.csv", "carga_inicial")
    cc = POS.drop_duplicates("KOSTL")[["KOSTL", "cost_center", "regional"]]
    W(pd.DataFrame(dict(KOKRS="ZP00", KOSTL=cc.KOSTL, KTEXT=cc.cost_center.str.split(" ", n=1).str[1].str[:40],
                        PRCTR="PC-" + cc.regional.replace("", "R1"), DATAB="20200101", DATBI="99991231")), "sap", "sap_centro_custo.csv", "carga_inicial")
    W(pd.DataFrame(dict(KNUMA=ACORDOS.KNUMA, BOART=ACORDOS.BOART, KUNNR=ACORDOS.KUNNR, ZZBASE_CALC=ACORDOS.ZZBASE_CALC,
                        KBETR=ACORDOS.KBETR, ZZVALOR_FIXO=ACORDOS.ZZVALOR_FIXO, WAERS="BRL", DATAB=ACORDOS.DATAB, DATBI=ACORDOS.DATBI,
                        ZZPERIODICIDADE=ACORDOS.ZZPERIODICIDADE)), "sap", "sap_acordos_rebate.csv", "carga_inicial")
    W(MBEW, "sap", "sap_custo_padrao.csv", "carga_inicial")
    log("sap cadastros")
    # pedidos (mensal)
    for mi in range(NM):
        p = PED[PED.mi == mi]
        W(pd.DataFrame(dict(VBELN=pad(p.VBELN, 10), POSNR=pad(p.POSNR, 6), AUDAT=ymd(p.AUDAT), KUNNR=p.KUNNR.values, MATNR=p.MATNR.values,
                            KWMENG=p.KWMENG.values, BMENG=p.BMENG.values, VRKME="CX", ABGRU=p.ABGRU.values)),
          "sap", f"sap_pedidos_{MESES[mi].strftime('%Y%m')}.csv", lote_mi(mi))
    log("sap pedidos")
    # faturamento (diario)
    f = FATU
    cols = dict(VBELN=pad(f.VBELN, 10), POSNR=pad(f.POSNR, 6), FKART=f.FKART.values, FKDAT=ymd(f.FKDAT), VKORG="ZP01", VTWEG=f.VTWEG.values,
                WERKS=f.WERKS.values, KUNNR=f.KUNNR.values, MATNR=f.MATNR.values, CHARG=f.CHARG.values, FKIMG=f.FKIMG.values,
                VRKME=f.VRKME.values, KZWI1=f.KZWI1.values, KZWI2=f.KZWI2.values, NETWR=f.NETWR.values, MWSBP=f.MWSBP.values,
                WAERK=f.WAERK.values, FKSTO=f.FKSTO.values,
                AUBEL=np.where(f.AUBEL.astype(str) == "", "", pad(f.AUBEL, 10)), VGBEL=pad(f.VGBEL, 10))
    FF = pd.DataFrame(cols); FF["_d"] = f.FKDAT.values; FF["_mi"] = f.mi.values
    for d, g in FF.groupby("_d"):
        mi = int(g._mi.iloc[0])
        W(g.drop(columns=["_d", "_mi"]), "sap", f"sap_faturamento_{pd.Timestamp(d).strftime('%Y%m%d')}.csv", lote_mi(mi))
    log("sap faturamento")
    a = ACD
    AA = pd.DataFrame(dict(RBUKRS=a.RBUKRS, GJAHR=a.GJAHR, POPER=a.POPER, BELNR=a.BELNR, DOCLN=a.DOCLN, BUDAT=ymd(a.BUDAT), BLART=a.BLART,
                           RACCT=a.RACCT, PRCTR=a.PRCTR, KOSTL=a.KOSTL, HSL=a.HSL.round(2), RHCUR=a.RHCUR, KUNNR=a.KUNNR,
                           MATKL_MM=a.MATKL_MM, AWREF=np.where(a.BLART == "RV", pd.Series(a.AWREF).astype(str).str.zfill(10), a.AWREF), SGTXT=a.SGTXT))
    AA["_mi"] = a.mi.values
    for mi, g in AA.groupby("_mi"):
        W(g.drop(columns="_mi"), "sap", f"sap_acdoca_{MESES[mi].strftime('%Y%m')}.csv", lote_mi(int(mi)))
    log("sap acdoca")

# ================================================================ BPC
def bpc_files():
    for ano in (2024, 2025, 2026):
        W(BPC_META[BPC_META.TIME.str.startswith(str(ano))], "planejamento", f"bpc_meta_vendas_{ano}.csv", "carga_inicial")
        W(BPC_ORC[BPC_ORC.TIME.str.startswith(str(ano))], "planejamento", f"bpc_orcamento_{ano}.csv", "carga_inicial")
    log("bpc")

# ================================================================ WORKDAY
def workday():
    for s, lote in SNAP_LOTE.items():
        W(WORKER[s], "workday", "workday_worker_report.csv", lote, obs=f"Relatório completo em {s.date()}")
        W(REQ_SNAP[s], "workday", "workday_job_requisitions.csv", lote, obs=f"Relatório completo em {s.date()}")
    jc = JOBCHG.copy(); d = pd.to_datetime(jc.Effective_Date)
    W(jc[d <= SNAPS[0]], "workday", "workday_job_change_events.csv", "carga_inicial")
    for s in SNAPS[1:]:
        W(jc[(d > s - pd.offsets.MonthEnd(1)) & (d <= s)], "workday", "workday_job_change_events.csv", SNAP_LOTE[s])
    for ano, df in PERF.items(): W(df, "workday", f"workday_performance_review_{ano}.csv", "carga_inicial")
    W(SURVEY, "workday", "workday_engagement_survey_2026.csv", "carga_inicial")
    W(SURVEY_Q, "workday", "workday_engagement_survey_questions.csv", "carga_inicial")
    log("workday")

# ================================================================ VEEVA
def veeva():
    W(ACC, "crm", "veeva_account.csv", "carga_inicial")
    for k, s in enumerate(SNAPS[1:]):    # delta de contas: mudanca de decil de potencial
        ids = rng.choice(ACC[ACC.RecordType_DeveloperName == "Professional_vod"].Id.values, 40, replace=False)
        dlt = ACC[ACC.Id.isin(ids)].copy()
        dlt["ZP_Decil_Potencial__c"] = (dlt.ZP_Decil_Potencial__c.astype(int) + rng.choice([-1, 1], len(dlt))).clip(1, 10).astype(str)
        dd = s - pd.Timedelta(days=int(rng.integers(3, 20)))
        dlt["LastModifiedDate"] = dd.strftime("%Y-%m-%dT14:00:00.000Z")
        W(dlt, "crm", "veeva_account.csv", SNAP_LOTE[s], obs="Delta: contas alteradas no mês (decil de potencial)")
    W(ADDR, "crm", "veeva_address_vod__c.csv", "carga_inicial")
    W(ATL, "crm", "veeva_account_territory_loader_vod__c.csv", "carga_inicial")
    W(PCRM[["Id", "Name", "Product_Type_vod__c", "External_ID_vod__c", "Therapeutic_Class_vod__c", "Company_Product_vod__c"]],
      "crm", "veeva_product_vod__c.csv", "carga_inicial")
    terr = TERR[["Id", "DeveloperName", "Name", "ParentTerritory2Id"]].assign(ZP_Tipo__c=TERR.tipo)
    for s, lote in SNAP_LOTE.items():
        W(terr, "crm", "veeva_territory2.csv", lote)
        W(usuarios(s) if False else USERS[s], "crm", "veeva_user.csv", lote, obs=f"Completo em {s.date()}")
        u = UTA[UTA._ini <= s].copy()
        u["ZP_Data_Fim__c"] = np.where(u._fim <= s, u._fim.dt.strftime("%Y-%m-%d"), "")
        W(u.drop(columns=["_ini", "_fim"]), "crm", "veeva_user_territory2_association.csv", lote, obs=f"Completo em {s.date()}")
    cm = CALL.Call_Date_vod__c.str[:7]
    for mi, m in enumerate(MESES):
        k = m.strftime("%Y-%m")
        W(CALL[cm == k], "crm", f"veeva_call2_vod__c_{m.strftime('%Y%m')}.csv", lote_mi(mi))
    sm = SAMPLE.Call_Date_vod__c.str[:7]
    for mi, m in enumerate(MESES):
        W(SAMPLE[sm == m.strftime("%Y-%m")], "crm", f"veeva_call2_sample_vod__c_{m.strftime('%Y%m')}.csv", lote_mi(mi))
    log("veeva visitas")
    c = CONS
    W(c[c.cap <= SNAPS[0]].drop(columns="cap"), "crm", "veeva_multichannel_consent_vod__c.csv", "carga_inicial")
    for s in SNAPS[1:]:
        W(c[(c.cap > s - pd.offsets.MonthEnd(1)) & (c.cap <= s)].drop(columns="cap"), "crm", "veeva_multichannel_consent_vod__c.csv", SNAP_LOTE[s])
    ini = pd.to_datetime(CAMP.Start_Date_vod__c)
    for s, lote in SNAP_LOTE.items():
        cp = CAMP[ini <= s].copy()
        cp["Status_vod__c"] = np.where(pd.to_datetime(cp.End_Date_vod__c) < s, "Completed_vod", "In_Progress_vod")
        W(cp, "crm", "veeva_campaign_vod__c.csv", lote, obs=f"Completo em {s.date()}")
    cid_ini = dict(zip(CAMP.Id, ini))
    ct_ini = CAMP_T.Campaign_vod__c.map(cid_ini)
    W(CAMP_T[ct_ini <= SNAPS[0]], "crm", "veeva_campaign_target_vod__c.csv", "carga_inicial")
    for s in SNAPS[1:]:
        W(CAMP_T[(ct_ini > s - pd.offsets.MonthEnd(1)) & (ct_ini <= s)], "crm", "veeva_campaign_target_vod__c.csv", SNAP_LOTE[s])
    em = MC_EV.dt.dt.to_period("M")
    for mi, m in enumerate(MESES):
        e = MC_EV[em == m]
        if len(e): W(e.drop(columns="dt"), "crm", f"veeva_multichannel_activity_line_vod__c_{m.strftime('%Y%m')}.csv", lote_mi(mi))
    ev_ini = pd.to_datetime(MEV.Start_Date_vod__c)
    ev_l = {i: lote_de(d.to_period("M")) for i, d in zip(MEV.Id, ev_ini)}
    for lote in sorted(set(ev_l.values())):
        ids = [i for i, l in ev_l.items() if l == lote]
        W(MEV[MEV.Id.isin(ids)], "crm", "veeva_medical_event_vod__c.csv", lote)
        W(MEV_ATT[MEV_ATT.Medical_Event_vod__c.isin(ids)], "crm", "veeva_event_attendee_vod__c.csv", lote)
    log("veeva demais")

# ================================================================ DISTRIBUIDORES (sell out, estoque, log)
LAYOUT = {}
for i in range(1, 26):
    c = f"DIST{i:02d}"
    LAYOUT[c] = "L1" if (i <= 8 or i == 12) else ("L2" if i <= 14 else ("L3" if i <= 20 else "L4"))
for c, *_ in REDES: LAYOUT[c] = "L5"
COD_DIST = {c: {s: f"{rng.integers(100000, 999999)}" for s in range(NP)} for c in LAYOUT if LAYOUT[c] == "L4"}
I6_SKUS = list(rng.choice(PI.index[PI.categoria == "G"].values, 3, replace=False))
I6_EAN = {s: ean13(f"789123499{k:03d}") for k, s in enumerate(I6_SKUS, 1)}
I4_FAKE = gera_cnpjs(40, CNPJ_USADOS)
I4_INV_PDV = rng.choice(PDV.index[PDV.fornecedor == "DIST11"].values, 15, replace=False)
def cnpj_invalido(c): return c[:-1] + str((int(c[-1]) + 3) % 10)
I4_INV = {PDV.CNPJ[p]: cnpj_invalido(PDV.CNPJ[p]) for p in I4_INV_PDV}
LOJA = {}
for rede, g in PDV[PDV.tipo == "Grande rede"].groupby("rede"):
    for k, p in enumerate(g.pdv_id, 1): LOJA[p] = f"LJ{k:04d}"
def prazo(mi):
    nxt = MESES[mi] + 1
    du = dias_uteis(nxt); return du[4]

def distribuidores():
    PMC = PF * 1.3483
    log_rows = {}
    cnpj = PDV.CNPJ.values
    for mi, m in enumerate(MESES):
        so = SO[:, mi]; nz = np.where(so > 0)[0]
        df = pd.DataFrame(dict(pdv=PP[nz], sku=PS[nz], q=so[nz], forn=FORN[PP[nz], mi]))
        comp = m.strftime("%Y%m")
        for cod, g in df.groupby("forn"):
            lay = LAYOUT[cod]
            cn = cnpj[g.pdv.values].copy()
            ean = PI.EAN11.values[g.sku.values].copy()
            if cod == "DIST11" and m >= pd.Period("2025-08", "M"):
                cn = np.array([I4_INV.get(x, x) for x in cn])
            if cod == "DIST18" and m >= pd.Period("2025-01", "M"):
                ean = np.array([I6_EAN.get(s, e) for s, e in zip(g.sku.values, ean)])
            q = g.q.values
            desc = np.array([DESC_BASE["Distribuidor"][k] for k in CAT[g.sku.values]])
            val = np.round(q * PF[g.sku.values, mi] * (1 - desc) * 1.12, 2)
            if cod in ("DIST07", "DIST11") and m >= pd.Period("2025-06", "M"):      # I4: farmacias fora do cadastro
                fk = I4_FAKE[:20] if cod == "DIST07" else I4_FAKE[20:]
                ex_s = rng.choice(PI.index[PI.categoria == "G"].values, (len(fk), 4))
                cn = np.concatenate([cn, np.repeat(fk, 4)]); sk_ex = ex_s.ravel()
                ean = np.concatenate([ean, PI.EAN11.values[sk_ex]]); qx = rng.integers(2, 40, len(sk_ex))
                q = np.concatenate([q, qx]); val = np.concatenate([val, np.round(qx * PF[sk_ex, mi] * .9, 2)])
                skus_all = np.concatenate([g.sku.values, sk_ex])
            else: skus_all = g.sku.values
            novo_i2 = cod == "DIST12" and m >= pd.Period("2026-07", "M")
            if lay == "L1" and not novo_i2:
                out = pd.DataFrame(dict(cnpj_farmacia=cn, ean=ean, ano_mes=m.strftime("%Y-%m"), quantidade=q, valor_venda=val)); sep, dec = ",", "."
            elif novo_i2:
                out = pd.DataFrame(dict(CNPJ=cn, COD_BARRAS=ean, DATA=m.start_time.strftime("%d/%m/%Y"), QTD=q, VLR=val)); sep, dec = ";", ","
            elif lay == "L2":
                out = pd.DataFrame(dict(CNPJ=cn, COD_EAN=ean, PERIODO=m.strftime("%m/%Y"), QTD=q, VLR_TOTAL=val)); sep, dec = ";", ","
            elif lay == "L3":
                out = pd.DataFrame(dict(CNPJ_CLIENTE=cn, EAN=ean, DATA_REF=m.start_time.strftime("%d/%m/%Y"), UNIDADES=q, FATURAMENTO=val)); sep, dec = "|", "."
            elif lay == "L4":
                out = pd.DataFrame(dict(CNPJ=cn, COD_PRODUTO_DIST=[COD_DIST[cod][s] for s in skus_all], MES=comp, QTD=q, VALOR=val)); sep, dec = ",", "."
            else:
                pv = g.pdv.values
                out = pd.DataFrame(dict(COD_LOJA=[LOJA[p] for p in pv], CNPJ_LOJA=cn, EAN=ean, DATA_INICIO=m.start_time.strftime("%Y-%m-%d"),
                                        DATA_FIM=m.end_time.strftime("%Y-%m-%d"), QTD_VENDIDA=q,
                                        VLR_VENDA_PMC=np.round(q * PMC[g.sku.values, mi] * .88, 2))); sep, dec = ";", ","
            nome = f"sellout_{cod}_{comp}.csv"
            lote = lote_mi(mi)
            W(out, "distribuidores", nome, lote, sep=sep, decimal=dec)
            prev = prazo(mi); rec = prev - pd.Timedelta(days=int(rng.integers(0, 4)))
            if cod == "DIST07" and comp == "202608": rec = prev + pd.Timedelta(days=12)        # I1
            log_rows.setdefault(lote, []).append((cod, nome, comp, prev.strftime("%Y-%m-%d"), rec.strftime("%Y-%m-%d %H:%M"), len(out)))
            if cod == "DIST03" and comp == "202605":                                            # I3
                nome2 = f"sellout_{cod}_{comp}_reenvio.csv"
                W(out, "distribuidores", nome2, lote, sep=sep, decimal=dec, obs="Reenvio do mesmo arquivo (I3)")
                log_rows[lote].append((cod, nome2, comp, prev.strftime("%Y-%m-%d"), (prev + pd.Timedelta(days=9)).strftime("%Y-%m-%d %H:%M"), len(out)))
        # estoque nos distribuidores (posicao semanal, sextas-feiras)
        sextas = pd.date_range(m.start_time, m.end_time, freq="W-FRI")
        for cod in [c for c in SUP if c.startswith("DIST")]:
            i = SUP_IDX[cod]; st_fim = STK[i, :, mi]; st_ini = STK[i, :, mi - 1] if mi else st_fim
            sks = np.where((st_fim > 0) | (st_ini > 0))[0]
            ncd = 1 + (int(cod[4:]) % 3); wcd = rng.dirichlet(np.ones(ncd) * 5)
            rows = []
            for sx in sextas:
                fr = sx.day / m.days_in_month
                q = np.rint(st_ini[sks] + (st_fim[sks] - st_ini[sks]) * fr).astype(int)
                for k in range(ncd):
                    qq = np.rint(q * wcd[k]).astype(int); ok = qq > 0
                    rows.append(pd.DataFrame(dict(data_posicao=sx.strftime("%Y-%m-%d"), codigo_cd=f"{cod}-CD{k + 1:02d}",
                                                  sku=sks[ok], qtd_estoque=qq[ok])))
            e = pd.concat(rows, ignore_index=True)
            lay = LAYOUT[cod]
            if lay == "L4": e.insert(2, "cod_produto_dist", [COD_DIST[cod][s] for s in e.sku])
            else: e.insert(2, "ean", PI.EAN11.values[e.sku.values])
            e = e.drop(columns="sku")
            sep = ";" if lay == "L2" or (cod == "DIST12" and m >= pd.Period("2026-07", "M")) else ("|" if lay == "L3" else ",")
            W(e, "distribuidores", f"estoque_{cod}_{m.strftime('%Y%m')}.csv", lote_mi(mi), sep=sep)
        if mi % 6 == 5: log(f"distribuidores {m}")
    for lote, rows in log_rows.items():
        W(pd.DataFrame(rows, columns=["cod_fornecedor", "arquivo", "competencia", "data_prevista", "data_hora_recebimento", "linhas"]),
          "distribuidores", "log_recebimento_sftp.csv", lote)
    # de-para (regras)
    dp = [(c, COD_DIST[c][s], PI.EAN11[s], PI.MATNR[s], PI.descricao[s].upper()[:40]) for c in COD_DIST for s in range(NP)]
    W(pd.DataFrame(dp, columns=["cod_distribuidor", "cod_produto_dist", "ean", "matnr", "descricao_distribuidor"]), "regras", "de_para_ean_distribuidor.csv", "carga_inicial")
    log("distribuidores ok")

# ================================================================ AUDITORIAS
def auditorias():
    reg_pdv = PDV.regiao_auditoria.values
    regs = sorted(set(reg_pdv)); RI = {r: i for i, r in enumerate(regs)}
    rp = np.array([RI[r] for r in reg_pdv[PP]])
    nm_mol = len(MOL_LIST)
    so_rm = np.zeros((len(regs), NP, NM)); pot = np.zeros((len(regs), nm_mol, NM))
    for mi in range(NM):
        np.add.at(so_rm, (rp, PS, mi), SO[:, mi])
        full = PORTE * POP_S * AFIN * REG_F * CAT_F * SAZ[CLS_P, mi] * TREND[mi] * ESCALA
        np.add.at(pot, (rp, SKU_MOL[PS], mi), full)
    sh_reg = MOL_SH[None, :] * rng.uniform(.8, 1.2, (len(regs), nm_mol))
    sh_reg[:, MOL_IDX["Sitagliptina"]] = .20; sh_reg[:, MOL_IDX["Empagliflozina + metformina"]] = .15
    EXP = 3.1
    reg_r5 = set(CID[CID.regional == "R5"].regiao_auditoria); reg_r3r6 = set(CID[CID.regional.isin(["R3", "R6"])].regiao_auditoria)
    reg_r2 = set(CID[CID.regional == "R2"].regiao_auditoria)
    zp_nome = {}
    for s in range(NP):
        mol = PI.molecula[s]; cat = PI.categoria[s]
        zp_nome[s] = PI.nome_comercial[s] if cat in "MS" else (f"{mol} ZanonPharma" if cat == "G" else PI.nome_comercial[s])
    classe_atc = {m[0]: m[2] for m in MOLS}
    lab_cat = {"Genéricos Alfa": "Genérico", "Laboratório Beta": "Genérico", "Gama Pharma": "Similar", "Delta Saúde": "Genérico", "Outros": "Referência"}
    for mi, m in enumerate(MESES):
        rows = []
        pf = PF[:, mi]
        for ri, rg in enumerate(regs):
            for mo in range(nm_mol):
                sks = np.where(SKU_MOL == mo)[0]
                zp_u = so_rm[ri, sks, mi] * EXP
                market = pot[ri, mo, mi] * EXP / max(sh_reg[ri, mo], .05) * rng.lognormal(0, .03)
                if market <= 0: continue
                zp_tot = zp_u.sum()
                comp = max(market - zp_tot, .05 * market)
                labs, w = CONC[MOL_LIST[mo]]; w = w.copy()
                mol = MOL_LIST[mo]
                if mol == "Losartana potássica" and rg in reg_r3r6 and pd.Period("2026-04", "M") <= m <= pd.Period("2026-09", "M"): w[labs.index("Genéricos Alfa")] *= 3
                if mol == "Atorvastatina cálcica" and rg in reg_r2 and m.year == 2026: w[labs.index("Laboratório Beta")] *= 2.2
                w = w / w.sum()
                f_i7 = .65 if (rg in reg_r5 and m == pd.Period("2026-03", "M")) else 1.0
                pmed = pf[sks].mean() * 1.3483 * .88
                agg = {}
                for s, u in zip(sks, zp_u):
                    if u <= 0: continue
                    k = (zp_nome[s], CAT_NOME[PI.categoria[s]]); a = agg.setdefault(k, [0.0, 0.0]); a[0] += u; a[1] += u * pf[s] * 1.3483 * .88
                for (pn, ct), (u, v) in agg.items():
                    rows.append((m.strftime("%Y%m"), rg, classe_atc[mol], CLASSES[MOL_CLS[mo]], mol, "ZanonPharma", pn, ct, int(round(u * f_i7)), round(v * f_i7, 2)))
                for lab, ww in zip(labs, w):
                    u = comp * ww * rng.lognormal(0, .04)
                    pn = "Outros" if lab == "Outros" else f"{sem_acento(mol.split()[0])[:5].capitalize()}{SUF[lab]}"
                    rows.append((m.strftime("%Y%m"), rg, classe_atc[mol], CLASSES[MOL_CLS[mo]], mol, lab, pn, lab_cat[lab],
                                 int(round(u * f_i7)), round(u * f_i7 * pmed * .9, 2)))
        A = pd.DataFrame(rows, columns=["PERIODO", "REGIAO_AUDITORIA", "CLASSE_ATC2", "CLASSE_TERAPEUTICA", "MOLECULA", "LABORATORIO",
                                        "PRODUTO", "CATEGORIA", "UNIDADES", "VALOR_PPP_RS"])
        A = A[A.UNIDADES > 0]
        W(A, "auditorias", f"auditoria_dispensacao_{m.strftime('%Y%m')}.csv", lote_mi(mi), sep=";", decimal=",")
    log("auditoria dispensacao")
    # prescricao
    med = MED.set_index("med_id")
    crm = med.crm.values[RX_PM]; uf = med.uf.values[RX_PM]; esp = med.especialidade.values[RX_PM]
    mol = np.array(MOL_LIST)[RX_PC]
    zp_prod = {}
    for mo, nmo in enumerate(MOL_LIST):
        sub = PI[PI.molecula == nmo]
        b = sub[sub.categoria == "M"].nome_comercial.tolist() + sub[sub.categoria == "S"].nome_comercial.tolist()
        zp_prod[mo] = b[0] if b else f"{nmo} ZanonPharma"
    zpn = np.array([zp_prod[c] for c in RX_PC])
    for (mi, zp, dcb, rest) in RX_OUT:
        m = MESES[mi]; per = m.strftime("%Y%m"); parts = []
        ok = zp > 0
        parts.append(pd.DataFrame(dict(PERIODO=per, CRM=crm[ok], UF_CRM=uf[ok], ESPECIALIDADE=esp[ok], MOLECULA=mol[ok], LABORATORIO="ZanonPharma", PRODUTO=zpn[ok], RECEITUARIOS=zp[ok])))
        ok = dcb > 0
        parts.append(pd.DataFrame(dict(PERIODO=per, CRM=crm[ok], UF_CRM=uf[ok], ESPECIALIDADE=esp[ok], MOLECULA=mol[ok], LABORATORIO="Prescrição por DCB", PRODUTO=mol[ok], RECEITUARIOS=dcb[ok])))
        # divide o restante entre os concorrentes da molecula
        lab_of = np.empty(len(rest), dtype=object)
        sobra = rest.copy()
        for nmo, (labs, w) in CONC.items():
            idx = np.where(mol == nmo)[0]
            if not len(idx): continue
            s_ = sobra[idx]; acum = np.zeros(len(idx), dtype=np.int64)
            wl = w / w.sum(); rem = 1.0
            for j, (lab, ww) in enumerate(zip(labs, wl)):
                if j == len(labs) - 1: q = s_ - acum
                else: q = rng.binomial(s_ - acum, min(ww / rem, 1)); rem -= ww
                acum += q
                okk = q > 0
                if okk.any():
                    ii = idx[okk]
                    pn = "Outros" if lab == "Outros" else f"{sem_acento(nmo.split()[0])[:5].capitalize()}{SUF[lab]}"
                    parts.append(pd.DataFrame(dict(PERIODO=per, CRM=crm[ii], UF_CRM=uf[ii], ESPECIALIDADE=esp[ii], MOLECULA=nmo, LABORATORIO=lab, PRODUTO=pn, RECEITUARIOS=q[okk])))
        P_ = pd.concat(parts, ignore_index=True).sort_values(["UF_CRM", "CRM", "MOLECULA", "LABORATORIO"])
        W(P_, "auditorias", f"auditoria_prescricao_{per}.csv", lote_mi(mi), sep=";")
    log("auditoria prescricao")

# ================================================================ RELATORIOS E REGRAS
def relatorios_regras():
    for mi in range(NM):
        g = REL[REL.mi_rel == mi]
        out = pd.DataFrame({"Competência": MESES[mi].strftime("%m/%Y"), "Regional": g.reg, "Canal": g.canal, "Categoria": g.cat,
                            "Receita Bruta (R$)": g.bruta.round(2), "Descontos (R$)": g.desc.round(2), "Devoluções (R$)": g.dev.round(2),
                            "Receita Líquida (R$)": g.liq.round(2), "Unidades": g.un.astype(int)})
        W(out, "relatorios", f"relatorio_comercial_{MESES[mi].strftime('%Y%m')}.csv", lote_mi(mi), sep=";", decimal=",")
        h = HC[HC.mes == MESES[mi]]
        W(pd.DataFrame({"Competência": MESES[mi].strftime("%m/%Y"), "Regional": h.regional_nome, "Cargo": h.cargo, "Headcount": h.conta_rep}),
          "relatorios", f"headcount_reportado_{MESES[mi].strftime('%Y%m')}.csv", lote_mi(mi), sep=";")
    mm = [(cl, PI.MATNR[s], "20240101", "99991231") for cl, sks in MIX_MIN.items() for s in sks]
    W(pd.DataFrame(mm, columns=["cluster_pdv", "matnr", "inicio_vigencia", "fim_vigencia"]), "regras", "mix_minimo.csv", "carga_inicial")
    cc = [(lab, mol, "Marca e genérico" if lab == "Laboratório Beta" else ("Referência" if lab == "Outros" else "Genérico"))
          for mol, (labs, w) in CONC.items() for lab in labs]
    W(pd.DataFrame(cc, columns=["laboratorio", "molecula", "tipo_portfolio"]), "regras", "concorrentes.csv", "carga_inicial")
    log("relatorios e regras")

if __name__ == "__main__":
    import shutil
    if os.path.exists(os.path.join(OUT, "dados")): shutil.rmtree(os.path.join(OUT, "dados"))
    def usuarios(snap):
        u = USR[USR.hire <= snap].copy()
        u["Username"] = [sem_acento(n).lower().replace(" ", ".") + f"{i % 97}@zanonpharma.com.br.crm" for i, n in zip(range(len(u)), u.nome)]
        u["Title"] = [JOB[POSR.loc[p].cargo][1] for p in u.pos]
        enc = u.term.notna() & (u.term <= snap)
        return pd.DataFrame(dict(Id=u.Id, Username=u.Username, Name=u.nome, EmployeeNumber=u.Employee_ID, Title=u.Title,
                                 IsActive=np.where(enc, "false", "true"), CreatedDate=u.hire.dt.strftime("%Y-%m-%dT11:00:00.000Z"),
                                 LastModifiedDate=np.where(enc, u.term.dt.strftime("%Y-%m-%dT21:00:00.000Z"), u.hire.dt.strftime("%Y-%m-%dT11:00:00.000Z"))))
    USERS = {s: usuarios(s) for s in SNAPS}
    etapas = sys.argv[1:] or ["sap", "bpc", "workday", "veeva", "distribuidores", "auditorias", "relatorios"]
    if "sap" in etapas: sap()
    if "bpc" in etapas: bpc_files()
    if "workday" in etapas: workday()
    if "veeva" in etapas: veeva()
    if "distribuidores" in etapas: distribuidores()
    if "auditorias" in etapas: auditorias()
    if "relatorios" in etapas: relatorios_regras()
    pd.DataFrame(MANIF).to_pickle(os.path.join(OUT, "manifesto_parcial.pkl"))
    log(f"arquivos: {len(MANIF)}  linhas: {sum(x['linhas'] for x in MANIF):,}")
