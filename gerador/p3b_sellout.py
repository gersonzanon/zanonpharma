# -*- coding: utf-8 -*-
"""Parte 3b: sell out por farmacia x SKU x mes, com as historias plantadas."""
from p3a_mercado import *

NPDV = len(PDV)
PF = np.array([pf_mes(m) for m in MESES]).T            # SKU x mes
CAT = PI.categoria.values
# desconto medio de canal (para calibrar receita liquida)
DESC_BASE = {"Distribuidor": {"G": .22, "S": .12, "P": .10, "M": .06},
             "Grande rede": {"G": .18, "S": .10, "P": .08, "M": .05},
             "Institucional": {"G": .25, "S": .15, "P": .12, "M": .08}}

# ---------------------------------------------------------------- sortimento (pares farmacia x SKU)
K_CL = {"A": 31, "B": 20, "C": 11, "D": 6}
MIX_MIN = {}
_ordem = PI.assign(v=PI["pop"] * PI.pf_2024 ** .3).sort_values("v", ascending=False)
_ordem = _ordem[~_ordem.molecula.isin(LANC)]
for cl, k in {"A": 26, "B": 18, "C": 12, "D": 7}.items():
    MIX_MIN[cl] = _ordem.index[:k].values
def sortimento():
    pv, sk, ini = [], [], []
    w_base = PI["pop"].values.copy()
    lanc_mi = np.array([MIDX.get(p, 0) if p >= MESES[0] else 0 for p in PI.lancamento])
    for p in PDV.itertuples():
        w = w_base.copy()
        w = w * np.select([CAT == "M", CAT == "S", CAT == "P"], [2.0, 2.6, 1.5], 1.0)
        if p.tipo == "Grande rede": w = w * np.where(np.isin(CAT, ["M", "P"]), 1.6, 1.0)
        if p.tipo == "Independente": w = w * np.where(CAT == "G", 1.4, 1.0)
        k = K_CL[p.cluster]
        obrig = [x for x in MIX_MIN[p.cluster] if rng.random() < .93]
        resto = np.setdiff1d(np.arange(NP), obrig)
        extra = max(k - len(obrig), 0)
        ww = w[resto]
        esc = list(obrig) + list(rng.choice(resto, extra, replace=False, p=ww / ww.sum()))
        for s in esc:
            pv.append(p.pdv_id); sk.append(s); ini.append(lanc_mi[s])
    # lancamentos (sitagliptina e Zanoglif): adocao gradual
    for mol, adesao in (("Sitagliptina", .55), ("Empagliflozina + metformina", .35)):
        sks = PI.index[PI.molecula == mol].values; l0 = MIDX[LANC[mol]]
        for p in PDV.itertuples():
            if rng.random() < adesao * (1.2 if p.cluster in "AB" else .8):
                for s in sks:
                    if s in sk[-0:] and False: pass
                    pv.append(p.pdv_id); sk.append(s); ini.append(l0 + int(rng.integers(0, 8)))
    d = pd.DataFrame(dict(pdv=pv, sku=sk, ini=ini)).drop_duplicates(["pdv", "sku"])
    return d.reset_index(drop=True)
PARES = sortimento()
PP = PARES.pdv.values; PS = PARES.sku.values; PINI = PARES.ini.values
NPAR = len(PARES)

# ---------------------------------------------------------------- demanda esperada (sem historias) - base da meta
PORTE = PDV.porte.values[PP]
REG_P = PDV.regional.map(REG_IDX).values[PP]
TIPO_P = PDV.tipo.values[PP]
POP_S = PI["pop"].values[PS]
AFIN = rng.lognormal(0, .35, NPAR)                     # afinidade fixa da farmacia com o SKU
REG_F = np.array([1.0, 1.0, .95, 1.02, .9, .92])[REG_P]
CAT_F = np.select([CAT[PS] == "M", CAT[PS] == "S", CAT[PS] == "P"], [2.4, 5.5, 2.4], 1.0)
CLS_P = SKU_CLS[PS]
def esperado(mi):
    return PORTE * POP_S * AFIN * REG_F * CAT_F * SAZ[CLS_P, mi] * TREND[mi] * (mi >= PINI)

# calibracao: receita liquida 2025 de ~R$ 3,33 bi no canal farmacia (institucional soma ~5%)
_canal = np.where(TIPO_P == "Grande rede", "Grande rede", "Distribuidor")
_desc = np.array([DESC_BASE[c][k] for c, k in zip(_canal, CAT[PS])])
_val = sum((esperado(mi) * PF[PS, mi] * (1 - _desc)).sum() for mi in range(12, 24))
ESCALA = 3.24e9 / _val
PLANO = np.zeros((NPAR, NM), dtype=np.float32)          # expectativa sem historias (base de meta/orcamento)
for mi in range(NM): PLANO[:, mi] = esperado(mi) * ESCALA

# ---------------------------------------------------------------- historias
FAT = np.ones((NPAR, NM), dtype=np.float32)
ZERA = np.zeros((NPAR, NM), dtype=bool)
GAB = {}                                                 # registros para o gabarito

# C1 - Rede Pampa (REDE04) descontinua 30 SKUs de maior valor (marcas, similares e MIP) em jun-ago/2026
pampa = PDV.rede.values[PP] == "REDE04"
_v = pd.Series(PLANO[pampa, 24:30].sum(axis=1) * PF[PS[pampa], 29]).groupby(PS[pampa]).sum()
_v = _v[np.isin(_v.index, PI.index[PI.categoria.isin(["M", "S", "P"])])].sort_values(ascending=False)
_tot = (PLANO[pampa, 24:30].sum(axis=1) * PF[PS[pampa], 29]).sum()
_sel = []; _ac = 0.0
for _s, _x in _v.iloc[3:].items():          # pula os 3 maiores; para em cerca de 35% do valor da rede
    if _ac / _tot >= .35 or len(_sel) >= 30: break
    _sel.append(_s); _ac += _x
C1_SKUS = np.array(_sel)
C1_M = [mi_("2026-06"), mi_("2026-07"), mi_("2026-08")]
m_c1 = pampa & np.isin(PS, C1_SKUS)
for k in C1_M: ZERA[m_c1, k] = True
# migracao para genericos da mesma molecula nas lojas Pampa
_mols = set(PI.molecula.values[C1_SKUS])
m_gen = pampa & (CAT[PS] == "G") & np.isin(PI.molecula.values[PS], list(_mols))
for k in C1_M: FAT[m_gen, k] *= 1.15
GAB["C1"] = dict(skus=PI.MATNR.values[C1_SKUS].tolist())

# C2 - falta de losartana (genérico) em abr-set/2026 no Nordeste (R6) e Sudeste (R3)
LOS = PI.index[(PI.molecula == "Losartana potássica") & (PI.categoria == "G")].values
m_c2 = np.isin(PS, LOS) & np.isin(REG_P, [REG_IDX["R3"], REG_IDX["R6"]])
C2_F = {"2026-04": (.45, .45), "2026-05": (.35, .55), "2026-06": (.6, .3), "2026-07": (.75, .15), "2026-08": (.85, .05), "2026-09": (.93, 0)}
for k, (f, z) in C2_F.items():
    FAT[m_c2, mi_(k)] *= f
    ZERA[m_c2 & (rng.random(NPAR) < z), mi_(k)] = True

# C7 - concorrente com desconto na atorvastatina no SP Interior (R2) em 2026
ATO = PI.index[(PI.molecula == "Atorvastatina cálcica")].values
m_c7 = np.isin(PS, ATO) & (REG_P == REG_IDX["R2"])
for k in range(mi_("2026-01"), NM):
    FAT[m_c7, k] *= {mi_("2026-01"): .9, mi_("2026-02"): .82}.get(k, .75)

# C8 - farmacias do NE sem compra por 3 meses ao trocar de distribuidor
m_c8 = np.isin(PP, C8_PDVS)
for k in ("2026-04", "2026-05", "2026-06"): ZERA[m_c8, mi_(k)] = True

# Campanhas (M2 e demais): uplift no grupo tratamento
CAMP_UP = []
for ef in CAMP_EFEITOS:
    cls_i = [CLS_IDX[c] for c in ef["classes"]]
    m_s = np.isin(CLS_P, cls_i)
    m_t = np.isin(PP, ef["trat"]) & m_s
    up = np.where(TIPO_P == "Independente", ef["up_i"], ef["up_r"])
    for per in ef["periodos"]:
        if per in MIDX: FAT[m_t, MIDX[per]] *= (1 + up[m_t])
    CAMP_UP.append(ef["nome"])

# P1 - indice de prescricao (marcas e similares) por regional x classe
m_ms = np.isin(CAT[PS], ["M", "S"])
for mi in range(NM):
    FAT[m_ms, mi] *= RX_IDX_C[REG_P[m_ms], CLS_P[m_ms], mi] ** .8

# ---------------------------------------------------------------- sell out realizado (unidades)
SO = np.zeros((NPAR, NM), dtype=np.int32)
_ruido = rng.lognormal(0, .18, (NPAR, NM)).astype(np.float32)
for mi in range(NM):
    lam = PLANO[:, mi] * FAT[:, mi] * _ruido[:, mi]
    lam[ZERA[:, mi]] = 0
    SO[:, mi] = rng.poisson(lam)

# fornecedor de cada farmacia por mes (C8: troca de distribuidor a partir de jul/2026)
FORN0 = PDV.fornecedor.values
FORN = np.tile(FORN0[:, None], (1, NM)).astype(object)
C8_NOVO = {}
for p in C8_PDVS:
    novo = "DIST21" if FORN0[p] != "DIST21" else "DIST09"
    C8_NOVO[p] = (FORN0[p], novo)
    FORN[p, mi_("2026-04"):] = novo

if __name__ == "__main__":
    print("pares", NPAR, "linhas sell out", int((SO > 0).sum()), "escala", round(ESCALA, 3))
    val = (SO * PF[PS]).sum(axis=0)
    print("valor PF por ano (bi):", [round(val[i:i + 12].sum() / 1e9, 2) for i in (0, 12, 24)])
    print("unid/linha", round(SO.sum() / (SO > 0).sum(), 1))
    cat_v = pd.Series((SO[:, 12:24].sum(axis=1) * PF[PS, 20])).groupby(CAT[PS]).sum()
    print((cat_v / cat_v.sum()).round(3).to_dict())
