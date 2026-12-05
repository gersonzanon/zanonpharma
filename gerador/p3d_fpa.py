# -*- coding: utf-8 -*-
"""Parte 3d: contabilidade (ACDOCA), verbas e rebates, despesas comerciais, BPC, custo padrao e relatorio comercial."""
import os, pickle
import p1_base
from p1_base import *
if os.environ.get("ZP_CACHE3"):
    for f in (os.environ["ZP_CACHE"], os.environ["ZP_CACHE3"]):
        _d = pickle.load(open(f, "rb")); globals().update(_d)
    p1_base.rng.bit_generator.state = _d["_rng"]
else:
    from p3c_sap import *

def mi_(s): return MIDX[pd.Period(s, "M")]
CLI_K = CLI.set_index("KUNNR")
FATU["regional"] = FATU.KUNNR.map(CLI_K.regional)
FATU["MATKL"] = FATU.MATNR.map(PI.set_index("MATNR").MATKL)
FATU["KONDM"] = FATU.MATNR.map(PI.set_index("MATNR").categoria)

# ---------------------------------------------------------------- ACDOCA - receita
CONTAS = {"1110100": "Bancos conta movimento", "1120100": "Clientes nacionais", "2130100": "Impostos sobre vendas a recolher",
          "2150100": "Provisão de verbas e rebates comerciais", "2110100": "Fornecedores e salários a pagar",
          "3010100": "Receita bruta de vendas", "3020100": "Descontos comerciais concedidos", "3030100": "Impostos sobre vendas",
          "3040100": "Devoluções de vendas", "3050100": "Verbas e rebates comerciais",
          "4110100": "Salários - força de vendas", "4110200": "Encargos sociais - força de vendas", "4120100": "Comissões e prêmios",
          "4130100": "Viagens e hospedagem", "4140100": "Amostras grátis", "4150100": "Eventos científicos",
          "4160100": "Trade marketing e campanhas"}
_belnr = [4900000000]
def novo_belnr():
    _belnr[0] += 1; return str(_belnr[0])

def acdoca_receita():
    g = FATU.groupby(["VBELN", "FKART", "FKDAT", "KUNNR", "regional", "MATKL", "FKSTO", "VGBEL", "mi"], as_index=False)[["KZWI1", "KZWI2", "NETWR", "MWSBP"]].sum()
    belnr_de = {v: novo_belnr() for v in g.VBELN.unique()}
    rows = []
    for r in g.itertuples(index=False):
        b = belnr_de[r.VBELN]; pc = f"PC-{r.regional}"
        sg = {1: 1, -1: -1}
        if r.FKART == "F2": lin = [("3010100", -r.KZWI1), ("3020100", r.KZWI2), ("1120100", r.NETWR), ("3030100", r.MWSBP), ("2130100", -r.MWSBP)]; bl = "RV"
        elif r.FKART == "RE": lin = [("3040100", r.NETWR), ("1120100", -r.NETWR), ("3030100", -r.MWSBP), ("2130100", r.MWSBP)]; bl = "RV"
        else: lin = [("3010100", r.KZWI1), ("3020100", -r.KZWI2), ("1120100", -r.NETWR), ("3030100", -r.MWSBP), ("2130100", r.MWSBP)]; bl = "RV"
        for conta, v in lin:
            rows.append((b, r.FKDAT, bl, conta, pc, "", round(v, 2), r.KUNNR, r.MATKL, str(r.VBELN),
                         {"F2": "Faturamento", "RE": "Devolução de venda", "S1": f"Estorno da nota {r.VGBEL}"}[r.FKART], r.mi))
    return rows

# ---------------------------------------------------------------- verbas e rebates
def acordos():
    rows = []; k = 5000000
    for c in CLI.itertuples():
        for ano in (2024, 2025, 2026):
            if c.canal == "Distribuidor":
                k += 1; rows.append((str(k), "ZREB", c.KUNNR, c.codigo, "LIQUIDA", round(rng.uniform(1.5, 3.0), 2), 0.0, f"{ano}0101", f"{ano}1231", "Trimestral"))
            elif c.canal == "Grande rede":
                k += 1; rows.append((str(k), "ZREB", c.KUNNR, c.codigo, "LIQUIDA", round(rng.uniform(2.0, 3.0), 2), 0.0, f"{ano}0101", f"{ano}1231", "Trimestral"))
                k += 1; rows.append((str(k), "ZVTR", c.KUNNR, c.codigo, "FIXA", 0.0, float(int(rng.uniform(80, 400)) * 1000), f"{ano}0101", f"{ano}1231", "Mensal (M+2)"))
            elif c.canal == "Associativismo":
                k += 1; rows.append((str(k), "ZVAS", c.KUNNR, c.codigo, "FIXA", 0.0, float(int(rng.uniform(20, 60)) * 1000), f"{ano}0101", f"{ano}1231", "Mensal (M+1)"))
    for c in CLI[CLI.canal == "Grande rede"].itertuples():   # enxoval de lancamento da sitagliptina
        k += 1; rows.append((str(k), "ZENX", c.KUNNR, c.codigo, "FIXA", 0.0, float(int(rng.uniform(30, 90)) * 1000), "20250301", "20250331", "Única"))
    return pd.DataFrame(rows, columns=["KNUMA", "BOART", "KUNNR", "codigo", "ZZBASE_CALC", "KBETR", "ZZVALOR_FIXO", "DATAB", "DATBI", "ZZPERIODICIDADE"])
ACORDOS = acordos()

F3_REDE = "REDE08"; F4_DIST = "DIST09"
def acdoca_verbas():
    rows = []; gab = {}
    f2 = FATU[(FATU.FKART == "F2") & (FATU.FKSTO == "")]
    base = f2.groupby(["KUNNR", "mi"])[["KZWI1", "NETWR"]].sum()
    devol = FATU[FATU.FKART == "RE"].groupby(["KUNNR", "mi"]).NETWR.sum()
    prov = {}   # (knuma, mi) -> valor
    for a in ACORDOS.itertuples():
        ini, fim = MIDX.get(pd.Period(a.DATAB[:6], "M")), MIDX.get(pd.Period(a.DATBI[:6], "M"))
        for mi in range(ini, fim + 1):
            if a.BOART == "ZREB":
                b = base.loc[(a.KUNNR, mi)] if (a.KUNNR, mi) in base.index else None
                if b is None: continue
                liq = b.NETWR - devol.get((a.KUNNR, mi), 0)
                usa_bruta = (a.codigo == F4_DIST and MESES[mi].year == 2026)     # F4
                v = (b.KZWI1 if usa_bruta else liq) * a.KBETR / 100
                if usa_bruta: gab.setdefault("F4", []).append((MESES[mi], round(b.KZWI1 * a.KBETR / 100, 2), round(liq * a.KBETR / 100, 2)))
            else:
                v = a.ZZVALOR_FIXO
            v = round(v, 2); prov[(a.KNUMA, mi)] = v
            b_ = novo_belnr(); d = MESES[mi].end_time.normalize()
            pc = f"PC-{CLI_K.loc[a.KUNNR].regional}"
            rows.append((b_, d, "SA", "3050100", pc, "", v, a.KUNNR, "", a.KNUMA, f"Provisão {a.BOART} {MESES[mi]}", mi))
            rows.append((b_, d, "SA", "2150100", pc, "", -v, a.KUNNR, "", a.KNUMA, f"Provisão {a.BOART} {MESES[mi]}", mi))
    # pagamentos
    for a in ACORDOS.itertuples():
        pc = f"PC-{CLI_K.loc[a.KUNNR].regional}"
        ms = sorted(mi for (kn, mi) in prov if kn == a.KNUMA)
        if not ms: continue
        pagar = []
        if a.ZZPERIODICIDADE == "Trimestral":
            for q in range(0, NM, 3):
                tri = [mi for mi in ms if q <= mi < q + 3]
                if tri and q + 3 < NM: pagar.append((q + 3, tri))
        elif a.ZZPERIODICIDADE.startswith("Mensal"):
            lag = 2 if "M+2" in a.ZZPERIODICIDADE else 1
            for mi in ms:
                if mi + lag < NM: pagar.append((mi + lag, [mi]))
        else: pagar.append((ms[-1] + 1, ms))
        for mp, ref in pagar:
            v = round(sum(prov[(a.KNUMA, x)] for x in ref), 2)
            du = DU[MESES[mp]]; d = du[min(9, len(du) - 1)]
            vezes = 1
            if a.codigo == F3_REDE and a.BOART == "ZVTR" and ref == [mi_("2026-06")]:
                vezes = 2; gab["F3"] = dict(knuma=a.KNUMA, valor=v, mes_pagamento=str(MESES[mp]))   # F3: pago em duplicidade
            for x in range(vezes):
                b_ = novo_belnr(); dd = d + pd.Timedelta(days=2 * x)
                txt = f"Pagamento {a.BOART} ref. {MESES[ref[0]]}" + (f" a {MESES[ref[-1]]}" if len(ref) > 1 else "")
                rows.append((b_, dd, "KZ", "2150100", pc, "", v, a.KUNNR, "", a.KNUMA, txt, mp))
                rows.append((b_, dd, "KZ", "1110100", pc, "", -v, a.KUNNR, "", a.KNUMA, txt, mp))
    return rows, gab, prov

# ---------------------------------------------------------------- despesas comerciais por centro de custo
SAL = {"Propagandista Vendedor": 9500, "Representante de Trade": 8200, "Gerente Distrital": 22000, "Gerente Regional de Vendas": 38000,
       "Key Account Manager": 26000, "Diretor Comercial": 68000}
def kostl_de(cc): return cc.split()[0].replace("CC-", "").replace("-", "")[:10]
POS["KOSTL"] = POS.cost_center.map(kostl_de)
def acdoca_despesas():
    rows = []
    amo_mes = SAMPLE.assign(mi=SAMPLE.Call_Date_vod__c.str[:7].map(lambda x: MIDX[pd.Period(x, "M")]),
                            setor=SAMPLE.Call2_vod__c.map(CALL.set_index("Id").Territory_vod__c))
    amo_mes = amo_mes.merge(SETORES[["setor", "distrito"]], on="setor", how="left").groupby(["distrito", "mi"]).Quantity_vod__c.sum()
    for mi, m in enumerate(MESES):
        ini, fim = m.start_time, m.end_time.normalize(); dias_m = m.days_in_month
        inf = 1.045 ** (m.year - 2024)
        o = OCUP[(OCUP.ini <= fim) & (OCUP.fim >= ini)].copy()
        o["dias"] = (o.fim.clip(upper=fim) - o.ini.clip(lower=ini)).dt.days + 1
        o = o.merge(POS[["pos", "cargo", "KOSTL", "regional", "distrito"]], on="pos")
        o["sal"] = o.cargo.map(SAL) * inf * o.dias / dias_m
        for kostl, g in o.groupby("KOSTL"):
            reg = g.regional.iloc[0] or "R1"; pc = f"PC-{reg}"
            sal = g.sal.sum(); campo = g.cargo.isin(["Propagandista Vendedor", "Representante de Trade"]).any()
            itens = [("4110100", sal), ("4110200", sal * .68), ("4120100", sal * rng.uniform(.10, .18))]
            if campo: itens.append(("4130100", (g.dias.sum() / dias_m) * 3200 * inf * rng.uniform(.85, 1.15)))
            if kostl.endswith("VIS"):
                q = amo_mes.get((g.distrito.iloc[0], mi), 0); itens.append(("4140100", q * 4.1 * inf))
            if kostl.endswith("TRD"): itens.append(("4160100", 28000 * inf * rng.uniform(.7, 1.3)))
            if kostl.endswith("GER"): itens.append(("4150100", 45000 * inf * rng.uniform(.3, 1.8)))
            b_ = novo_belnr(); d = fim
            for conta, v in itens:
                rows.append((b_, d, "SA", conta, pc, kostl, round(v, 2), "", "", "", f"Despesas {CONTAS[conta].lower()} {m}", mi))
            tot = round(sum(round(v, 2) for _, v in itens), 2)
            rows.append((b_, d, "SA", "2110100", pc, "", -tot, "", "", "", f"Despesas a pagar {m}", mi))
    return rows

_r1 = acdoca_receita(); _r2, GAB_FPA, PROV = acdoca_verbas(); _r3 = acdoca_despesas()
ACD = pd.DataFrame(_r1 + _r2 + _r3, columns=["BELNR", "BUDAT", "BLART", "RACCT", "PRCTR", "KOSTL", "HSL", "KUNNR", "MATKL_MM", "AWREF", "SGTXT", "mi"])
ACD["RBUKRS"] = "ZP01"; ACD["GJAHR"] = ACD.BUDAT.dt.year; ACD["POPER"] = ACD.BUDAT.dt.month.map(lambda x: f"{x:03d}")
ACD["DOCLN"] = ACD.groupby("BELNR").cumcount().add(1).map(lambda x: f"{x:06d}")
ACD["RHCUR"] = "BRL"

# ---------------------------------------------------------------- custo padrao (MBEW)
CUSTO_F = {"G": .38, "S": .30, "P": .34, "M": .18}
def custo_padrao():
    rows = []
    for p in PI.itertuples():
        base = p.pf_2024 * CUSTO_F[p.categoria] * rng.uniform(.9, 1.1)
        for ano in (2024, 2025, 2026):
            for bw in ("1000", "2000", "3000"):
                rows.append((p.MATNR, bw, ano, round(base * 1.05 ** (ano - 2024) * (1 + .01 * int(bw[0])), 2), 1))
    return pd.DataFrame(rows, columns=["MATNR", "BWKEY", "GJAHR", "STPRS", "PEINH"])
MBEW = custo_padrao()

# ---------------------------------------------------------------- BPC: meta de vendas e orcamento
REAJ_PLANO = {2024: .045, 2025: .045, 2026: .04}
def bpc():
    meta = []; orc = []
    sku_m = PI.MATNR.values; sku_c = PI.categoria.values
    clientes = [(c, SI_PLAN[SUP_IDX[c]]) for c in SUP] + [(c, SI_INST[i]) for i, c in enumerate(INST_COD)]
    pf_plano = np.zeros((NP, NM))
    f = 1.0
    for mi, m in enumerate(MESES):
        if m.month == 4 and m.year > 2024: f *= 1 + REAJ_PLANO[m.year]
        pf_plano[:, mi] = PF[:, 0] * f * (1 + REAJ_PLANO[2024] if m >= pd.Period("2024-04", "M") else 1)
    custo = MBEW[MBEW.BWKEY == "1000"].pivot(index="MATNR", columns="GJAHR", values="STPRS").loc[sku_m].values
    agg = {}
    for cod, q in clientes:
        ci = CLI_I.loc[cod]; canal = ci.canal
        amb = .975 * rng.uniform(.99, 1.01)
        for mi, m in enumerate(MESES):
            qq = np.rint(q[:, mi] * amb)
            nz = np.where(qq > 0)[0]
            desc = np.array([DESC_BASE[canal][k] for k in sku_c[nz]])
            vl = qq[nz] * pf_plano[nz, mi] * (1 - desc)
            t = f"{m.year}.{m.month:02d}"
            for s, u, v in zip(nz, qq[nz], vl):
                meta.append(("ORCADO", t, "ZP01", ci.KUNNR, sku_m[s], "QTD_META", int(u)))
                meta.append(("ORCADO", t, "ZP01", ci.KUNNR, sku_m[s], "VLR_META_LIQ", round(v, 2)))
                key = (t, ci.regional, canal, sku_m[s])
                a = agg.setdefault(key, [0.0, 0.0, 0.0])
                a[0] += u * pf_plano[s, mi]; a[1] += u * pf_plano[s, mi] - v; a[2] += u * custo[s, m.year - 2024]
    for (t, reg, canal, mat), (rb, ds, cpv) in agg.items():
        for acc, v in (("RECEITA_BRUTA", rb), ("DESCONTOS", ds), ("RECEITA_LIQUIDA", rb - ds), ("CPV", cpv)):
            orc.append(("ORCADO", t, "ZP01", REGIONAIS[reg][1], canal, mat, acc, round(v, 2)))
    M = pd.DataFrame(meta, columns=["VERSION", "TIME", "ENTITY", "CUSTOMER", "PRODUCT", "ACCOUNT", "SIGNEDDATA"])
    O = pd.DataFrame(orc, columns=["VERSION", "TIME", "ENTITY", "REGIONAL", "CANAL", "PRODUCT", "ACCOUNT", "SIGNEDDATA"])
    return M, O
BPC_META, BPC_ORC = bpc()

# ---------------------------------------------------------------- relatorio comercial mensal (o que a diretoria ve)
def relatorio():
    f = FATU.copy()
    ult = {mi: DU[m][-1] for mi, m in enumerate(MESES)}
    f["mi_rel"] = f.mi
    f.loc[f.FKDAT == f.mi.map(ult), "mi_rel"] = f.mi + 1                           # F1: corte em D-1
    inc = ((f.FKART == "F2") & ((f.FKSTO == "") | f.VBELN.isin(F5_NOTAS))) | ((f.FKART == "RE") & (f.mi != mi_("2026-03")))  # F5 e F2
    f = f[inc & (f.mi_rel < NM)]
    f["sinal"] = np.where(f.FKART == "RE", -1, 1)
    f["canal"] = f.KUNNR.map(CLI_K.canal)
    f["reg"] = f.regional.map({k: v[1] for k, v in REGIONAIS.items()})
    f["cat"] = f.KONDM.map(CAT_NOME)
    f["bruta"] = np.where(f.FKART == "F2", f.KZWI1, 0); f["desc"] = np.where(f.FKART == "F2", f.KZWI2, 0)
    f["dev"] = np.where(f.FKART == "RE", f.NETWR, 0); f["un"] = f.FKIMG * f.sinal
    g = f.groupby(["mi_rel", "reg", "canal", "cat"], as_index=False)[["bruta", "desc", "dev", "un"]].sum()
    g["liq"] = g.bruta - g.desc - g.dev
    return g
REL = relatorio()

if __name__ == "__main__":
    print("ACDOCA", len(ACD), ACD.BLART.value_counts().to_dict(), "saldo", round(ACD.HSL.sum(), 2))
    print("acordos", len(ACORDOS), "meta", len(BPC_META), "orc", len(BPC_ORC), "rel", len(REL))
    print(GAB_FPA.get("F3"), GAB_FPA.get("F4", [])[:2])
    rec = -ACD[ACD.RACCT == "3010100"].groupby(ACD.GJAHR).HSL.sum() / 1e9
    print("receita bruta contabil", rec.round(3).to_dict())
    desp = ACD[ACD.RACCT.str.startswith("4")].groupby(ACD.GJAHR).HSL.sum() / 1e6
    print("despesas (mi)", desp.round(1).to_dict())
