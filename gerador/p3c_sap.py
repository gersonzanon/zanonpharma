# -*- coding: utf-8 -*-
"""Parte 3c: sell in (estoque no canal), pedidos e faturamento SAP, institucional, devolucoes e cancelamentos."""
from p3b_sellout import *

# ---------------------------------------------------------------- fornecedores (clientes diretos que revendem)
SUP = list(CLI[CLI.canal.isin(["Distribuidor", "Grande rede"])].codigo)
SUP_IDX = {c: i for i, c in enumerate(SUP)}
NS = len(SUP)
SO_SUP = np.zeros((NS, NP, NM)); PLAN_SUP = np.zeros((NS, NP, NM))
for mi in range(NM):
    si = np.array([SUP_IDX[f] for f in FORN[PP, mi]])
    np.add.at(SO_SUP, (si, PS, mi), SO[:, mi])
    si0 = np.array([SUP_IDX[f] for f in FORN0[PP]])
    np.add.at(PLAN_SUP, (si0, PS, mi), PLANO[:, mi])
SUP_TIPO = np.array(["Distribuidor" if s.startswith("DIST") else "Grande rede" for s in SUP])
SUP_REG = CLI.set_index("codigo").loc[SUP, "regional"].values

# cobertura de estoque (dias) por fornecedor e mes
COV = np.zeros((NS, NM))
base_cov = np.where(SUP_TIPO == "Distribuidor", 30 + rng.normal(0, 3, NS), 25 + rng.normal(0, 2, NS))
for mi, m in enumerate(MESES):
    COV[:, mi] = base_cov + rng.normal(0, 1.5, NS) + (4 if m.month == 3 else 0)   # C6: compra antecipada em marco
C3_PATH = {"2025-01": 30, "2025-02": 30, "2025-03": 45, "2025-04": 42, "2025-05": 42, "2025-06": 58, "2025-07": 55, "2025-08": 55,
           "2025-09": 75, "2025-10": 72, "2025-11": 72, "2025-12": 95, "2026-01": 83, "2026-02": 70, "2026-03": 55, "2026-04": 42, "2026-05": 33}
d5 = SUP_IDX["DIST05"]
for k, v in C3_PATH.items(): COV[d5, mi_(k)] = v

def estoque(so, cov, init_cov, fixo=None):
    si = np.zeros_like(so); st = np.zeros_like(so)
    prev = so[..., 0] * init_cov[:, None] / 30
    for mi in range(so.shape[-1]):
        alvo = cov[:, mi][:, None] / 30 * so[..., mi]
        x = so[..., mi] + alvo - prev
        neg = x < 0
        si[..., mi] = np.where(neg, 0, x)
        st[..., mi] = np.where(neg, np.maximum(prev - so[..., mi], 0), alvo)
        if fixo is not None:                       # entrega limitada (C2): faturado fixo, estoque pelo fluxo
            f = fixo[..., mi]; ok = ~np.isnan(f)
            si[..., mi] = np.where(ok, f, si[..., mi])
            st[..., mi] = np.where(ok, np.maximum(prev + np.nan_to_num(f) - so[..., mi], 0), st[..., mi])
        prev = st[..., mi]
    return si, st
COV_PLAN = np.tile(base_cov[:, None], (1, NM))
SI_PLAN, _ = estoque(PLAN_SUP, COV_PLAN, base_cov)
# C2: pedido (KWMENG) = demanda planejada; faturado (BMENG) = cerca de 40% do pedido em abr-mai/2026
C2_SUP = [i for i, r in enumerate(SUP_REG) if r in ("R3", "R6")]
C2_MESES = [mi_("2026-04"), mi_("2026-05")]
FIXO = np.full(SO_SUP.shape, np.nan)
for i in C2_SUP:
    for s in LOS:
        for k in C2_MESES: FIXO[i, s, k] = .4 * SI_PLAN[i, s, k] * rng.uniform(.9, 1.1)
SI, STK = estoque(SO_SUP, COV, base_cov, FIXO)
SI = np.rint(SI).astype(np.int64); STK = np.rint(STK).astype(np.int64)

# ---------------------------------------------------------------- institucional
INST_COD = list(CLI[CLI.canal == "Institucional"].codigo)
INST_SKUS = PI.index[PI.classe.isin(["ANTI", "DOR", "GAST"]) | ((PI.classe == "CARD") & (PI.categoria == "G"))].values
SI_INST = np.zeros((len(INST_COD), NP, NM), dtype=np.int64)
_alvo_inst = 3.33e9 / .95 * .05 / 12 / len(INST_COD)
for i, c in enumerate(INST_COD):
    sks = rng.choice(INST_SKUS, 25, replace=False)
    w = rng.dirichlet(np.ones(25) * 2)
    for mi in range(NM):
        val = _alvo_inst * TREND[mi] * rng.lognormal(0, .15)
        for s, ww in zip(sks, w):
            SI_INST[i, s, mi] = int(val * ww / (PF[s, mi] * .75) * SAZ[SKU_CLS[s], mi])

# ---------------------------------------------------------------- condicoes de desconto (ZDES) por cliente x grupo de preco (KONDM)
def condicoes_desconto():
    rows = []
    for c in CLI.itertuples():
        if c.canal == "Associativismo": continue
        base = DESC_BASE[c.canal]
        var = rng.normal(0, .015)
        for ano in (2024, 2025, 2026):
            for k in "GSPM":
                d = max(base[k] + var + rng.normal(0, .005), .01)
                rows.append((c.KUNNR, c.codigo, k, f"{ano}0101", f"{ano}1231" if not (ano == 2026 and k == "G") else "20260331", round(d * 100, 2)))
                if ano == 2026 and k == "G":       # F6: desconto de genericos sobe 4 p.p. a partir de abr/2026
                    rows.append((c.KUNNR, c.codigo, k, "20260401", "20261231", round((d + .04) * 100, 2)))
    return pd.DataFrame(rows, columns=["KUNNR", "codigo", "KONDM", "DATAB", "DATBI", "KBETR"])
ZDES = condicoes_desconto()
def desc_de(codigo, mi):
    m = MESES[mi]; d = int(m.start_time.strftime("%Y%m%d"))
    z = ZDES[(ZDES.codigo == codigo) & (ZDES.DATAB.astype(int) <= d) & (ZDES.DATBI.astype(int) >= d)]
    return dict(zip(z.KONDM, z.KBETR / 100))

# ---------------------------------------------------------------- pedidos e faturamento
CLI_I = CLI.set_index("codigo")
WERKS_REG = {"R1": "1000", "R2": "1000", "R4": "1000", "R3": "2000", "R5": "2000", "R6": "3000"}
TAXA_IMP = .12

def dias_pedido(codigo, mi):
    du = DU[MESES[mi]]
    if codigo.startswith("DIST"): d = du[du.weekday.isin([0, 3])]
    elif codigo.startswith("REDE"): d = du[du.weekday == 1]
    else: d = du[[min(3, len(du) - 1), min(13, len(du) - 1)]]
    return d if len(d) else du[:1]

def gera_faturamento():
    ped_rows, fat_rows = [], []
    seq_ord = 1000000; seq_fat = 90000000; seq_rem = 80000000
    canc_forcados = {mi_("2026-04"): 6}
    sku_matnr = PI.MATNR.values; sku_kondm = PI.categoria.values
    for mi, m in enumerate(MESES):
        fat_mes = []
        clientes = [(c, SI[SUP_IDX[c], :, mi], SI_PLAN[SUP_IDX[c], :, mi]) for c in SUP] + \
                   [(c, SI_INST[i, :, mi], SI_INST[i, :, mi]) for i, c in enumerate(INST_COD)]
        pf = PF[:, mi]
        for cod, qtd, plan in clientes:
            ci = CLI_I.loc[cod]
            dias = dias_pedido(cod, mi)
            w = np.ones(len(dias))
            if cod == "DIST05" and MESES[mi].strftime("%Y-%m") in ("2025-03", "2025-06", "2025-09", "2025-12"):
                w[-2:] = 6.0                         # C3: sell in empurrado nos ultimos dias do trimestre
            w = w / w.sum()
            desc = desc_de(cod, mi)
            sks = np.where((qtd > 0) | (plan > 0))[0]
            if len(sks) == 0: continue
            # matriz SKU x dia
            Q = np.array([rng.multinomial(int(qtd[s]), w) for s in sks])
            c2 = (SUP_IDX.get(cod, -1) in C2_SUP) and (mi in C2_MESES)
            for j, dia in enumerate(dias):
                itens = np.where(Q[:, j] > 0)[0] if not c2 else np.arange(len(sks))
                if len(itens) == 0: continue
                seq_ord += 1; seq_fat += 1; seq_rem += 1
                d_ped = dia - pd.offsets.BDay(1)
                posnr = 0; fat_itens = []
                for it in itens:
                    s = sks[it]; bm = int(Q[it, j]); kw = bm; abgru = ""
                    if c2 and s in LOS:
                        kw = int(max(plan[s] * w[j], bm));
                        if bm == 0: abgru = "Z1"
                    elif bm > 0 and rng.random() < .006:
                        kw = int(bm / rng.uniform(.3, .9))
                    if kw == 0: continue
                    posnr += 10
                    ped_rows.append((seq_ord, posnr, d_ped, ci.KUNNR, sku_matnr[s], kw, bm, abgru, mi))
                    if bm > 0: fat_itens.append((posnr, s, bm))
                if not fat_itens: continue
                for posnr, s, bm in fat_itens:
                    k1 = round(bm * pf[s], 2); dsc = desc.get(sku_kondm[s], 0.0)
                    k2 = round(k1 * dsc, 2); net = round(k1 - k2, 2)
                    fat_mes.append([seq_fat, posnr, "F2", dia, ci.VTWEG, WERKS_REG[ci.regional], ci.KUNNR, sku_matnr[s],
                                    f"B{dia.strftime('%y%m')}{s:03d}", bm, "CX", k1, k2, net, round(net * TAXA_IMP, 2), "BRL", "",
                                    seq_ord, seq_rem, cod, mi])
        F = pd.DataFrame(fat_mes, columns=["VBELN", "POSNR", "FKART", "FKDAT", "VTWEG", "WERKS", "KUNNR", "MATNR", "CHARG", "FKIMG",
                                           "VRKME", "KZWI1", "KZWI2", "NETWR", "MWSBP", "WAERK", "FKSTO", "AUBEL", "VGBEL", "codigo", "mi"])
        # cancelamentos (S1) - 0,3% das notas; F5 forca 6 em abr/2026
        notas = F.VBELN.unique()
        k = canc_forcados.get(mi, max(1, int(len(notas) * .003)))
        canc = rng.choice(notas, k, replace=False)
        F.loc[F.VBELN.isin(canc), "FKSTO"] = "X"
        S1 = F[F.VBELN.isin(canc)].copy()
        mapa = {}
        for v in canc: seq_fat += 1; mapa[v] = seq_fat
        S1["VGBEL"] = S1.VBELN; S1["VBELN"] = S1.VBELN.map(mapa); S1["FKART"] = "S1"; S1["FKSTO"] = ""
        # devolucoes (RE): ~70% dos clientes com 1 nota de devolucao no mes
        re_rows = []
        for cod, g in F.groupby("codigo"):
            if rng.random() > .7: continue
            seq_fat += 1
            amostra = g.sample(min(len(g), int(rng.integers(3, 9))), random_state=int(rng.integers(1e9)))
            du = DU[MESES[mi]]; dia = du[int(rng.integers(0, len(du)))]
            for p_, (_, r) in enumerate(amostra.iterrows(), 1):
                q = max(1, int(r.FKIMG * rng.uniform(.01, .04)))
                k1 = round(q * PF[PI.index[PI.MATNR == r.MATNR][0], mi], 2); k2 = round(k1 * (r.KZWI2 / r.KZWI1 if r.KZWI1 else 0), 2)
                net = round(k1 - k2, 2)
                re_rows.append([seq_fat, p_ * 10, "RE", dia, r.VTWEG, r.WERKS, r.KUNNR, r.MATNR, r.CHARG, q, "CX", k1, k2, net,
                                round(net * TAXA_IMP, 2), "BRL", "", "", r.VBELN, cod, mi])
        RE = pd.DataFrame(re_rows, columns=F.columns)
        fat_rows.append(pd.concat([F, S1, RE], ignore_index=True))
    P = pd.DataFrame(ped_rows, columns=["VBELN", "POSNR", "AUDAT", "KUNNR", "MATNR", "KWMENG", "BMENG", "ABGRU", "mi"])
    FAT_ = pd.concat(fat_rows, ignore_index=True)
    return P, FAT_
PED, FATU = gera_faturamento()
F5_NOTAS = FATU[(FATU.FKSTO == "X") & (FATU.mi == mi_("2026-04"))].VBELN.unique()

if __name__ == "__main__":
    print("pedidos", len(PED), "faturamento", len(FATU), FATU.FKART.value_counts().to_dict())
    f2 = FATU[(FATU.FKART == "F2") & (FATU.FKSTO == "")]
    rec = f2.groupby(f2.FKDAT.dt.year)[["KZWI1", "NETWR"]].sum() / 1e9
    print(rec.round(3))
    print("DIST05 sell in / sell out:", (SI[d5].sum(axis=0)[[mi_(x) for x in ("2025-11", "2025-12", "2026-01")]] / SO_SUP[d5].sum(axis=0)[[mi_(x) for x in ("2025-11", "2025-12", "2026-01")]]).round(2))
