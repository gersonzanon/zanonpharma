# -*- coding: utf-8 -*-
"""Parte 3a: prescricao (auditoria de receituario), sell out por farmacia e indices de mercado."""
import os, pickle
import p1_base
from p1_base import *
if os.environ.get("ZP_CACHE"):
    _d = pickle.load(open(os.environ["ZP_CACHE"], "rb")); globals().update(_d); p1_base.rng.bit_generator.state = _d["_rng"]
else:
    from p2c_atividades import *

PI = PROD.reset_index(drop=True)
MOL_LIST = [m[0] for m in MOLS]
MOL_IDX = {m: i for i, m in enumerate(MOL_LIST)}
MOL_CLS = np.array([m[1] for m in MOLS]); MOL_SH = np.array([m[7] for m in MOLS])
MOL_SH[MOL_IDX["Sitagliptina"]] = 0.0; MOL_SH[MOL_IDX["Empagliflozina + metformina"]] = 0.0
SKU_MOL = PI.molecula.map(MOL_IDX).values
REG_LIST = list(REGIONAIS); REG_IDX = {r: i for i, r in enumerate(REG_LIST)}
LABS = ["Genéricos Alfa", "Laboratório Beta", "Gama Pharma", "Delta Saúde", "Outros"]
SUF = {"Genéricos Alfa": "al", "Laboratório Beta": "bet", "Gama Pharma": "gam", "Delta Saúde": "del", "Outros": "ref"}
# concorrentes por molecula (2 a 3) e pesos
CONC = {}
for i, m in enumerate(MOL_LIST):
    k = 3 if i % 3 else 2
    labs = list(rng.choice(LABS[:4], k, replace=False)) + ["Outros"]
    if m == "Losartana potássica": labs = ["Genéricos Alfa", "Laboratório Beta", "Gama Pharma", "Outros"]
    if m == "Atorvastatina cálcica": labs = ["Laboratório Beta", "Genéricos Alfa", "Delta Saúde", "Outros"]
    w = rng.dirichlet(np.ones(len(labs)) * 3); CONC[m] = (labs, w)

def mi_(s): return MIDX[pd.Period(s, "M")]

# ---------------------------------------------------------------- sazonalidade e tendencia
def sazonal(classe, m):
    mes = m.month; ano = m.year
    if classe == "RESP":
        amp = {2024: .30, 2025: .45, 2026: .30}[ano]
        return 1 + amp * {4: .5, 5: 1, 6: 1, 7: .6}.get(mes, 0) - .08 * (mes in (11, 12, 1, 2))
    if classe == "ANTI": return 1 + .15 * (mes in (5, 6, 7, 8)) - .05 * (mes in (12, 1))
    if classe == "VITA": return 1 + .1 * (mes in (1, 2)) - .04 * (mes in (6, 7))
    if classe == "DOR": return 1 + .05 * (mes in (6, 7))
    return 1.0
SAZ = np.array([[sazonal(c, m) for m in MESES] for c in CLASSES])          # classes x meses
CLS_IDX = {c: i for i, c in enumerate(CLASSES)}
SKU_CLS = PI.classe.map(CLS_IDX).values
TREND = np.array([1.0015 ** i for i in range(NM)]) * (1 + .012 * rng.standard_normal(NM))

# ---------------------------------------------------------------- PRESCRICAO
def prescricao():
    n = len(MED)
    esp = MED.especialidade.values
    pares_med, pares_mol, pares_lam = [], [], []
    for i in range(n):
        cls_w = ESPEC[esp[i]][1]
        cand = [MOL_IDX[m[0]] for m in MOLS if m[1] in cls_w and m[1] != "VITA" or (m[1] == "VITA" and "VITA" in cls_w)]
        w = np.array([cls_w[MOLS[c][1]] * MOLS[c][5] for c in cand]); w = w / w.sum()
        k = min(len(cand), int(rng.integers(2, 4)))
        for c in rng.choice(cand, k, replace=False, p=w):
            pares_med.append(i); pares_mol.append(c)
    pm = np.array(pares_med); pc = np.array(pares_mol)
    pot = MED.potencial.values[pm]; pot = pot / pot.mean()
    lam = 2.6 * pot * rng.lognormal(0, .2, len(pm))
    # recencia de visita
    calls = CALLS_MES[pm]                                  # pares x meses
    last = np.full(len(pm), -1)
    ZP_RX = np.zeros((len(REG_LIST), len(MOL_LIST), NM)); RX_ALL = np.zeros_like(ZP_RX)
    reg_p = MED.regional.map(REG_IDX).values[pm]
    cls_p = np.array([CLS_IDX[x] for x in MOL_CLS[pc]])
    out = []
    sampled_ever = np.zeros(n, dtype=bool)
    fator_rec = np.array([1.15, 1.1, .95, .78, .62, .5])
    # setor com ocupante novo (menos de 3 meses) ou vago
    inv = {v: k for k, v in TERR_ID.items()}
    u = UTA.copy(); u["setor"] = u.Territory2Id.map(inv)
    setores_v = SETORES[SETORES.tipo_setor == "Visitação médica"].setor.values
    sidx = {x: i for i, x in enumerate(setores_v)}
    novo = np.zeros((len(setores_v), NM), dtype=bool); novo2 = np.zeros_like(novo)
    for r in u[u.setor.isin(sidx)].itertuples():
        for mi_k, mm in enumerate(MESES):
            pass
    for r in u[u.setor.isin(sidx)][["setor", "_ini"]].itertuples(index=False):
        a = r[1]
        if a <= pd.Timestamp("2024-01-01"): continue
        for mi_k, mm in enumerate(MESES):
            dd = (mm.start_time - a).days
            if 0 <= dd < 90: novo[sidx[r[0]], mi_k] = True
            elif 90 <= dd < 180: novo2[sidx[r[0]], mi_k] = True
    set_p = np.array([sidx[x] for x in MED.setor.values[pm]])
    zi = MOL_IDX["Empagliflozina + metformina"]; si = MOL_IDX["Sitagliptina"]
    for mi, m in enumerate(MESES):
        last = np.where(calls[:, mi] > 0, mi, last)
        gap = np.where(last < 0, 2, mi - last); gap = np.clip(gap, 0, 5)
        sampled_ever |= ZANOGLIF_AMOSTRA[:, mi]
        tot = rng.poisson(lam * SAZ[cls_p, mi] * TREND[mi])
        fr = fator_rec[gap]; fr = np.where(novo[set_p, mi], np.minimum(fr, .72), np.where(novo2[set_p, mi], np.minimum(fr, .88), fr))
        sh = MOL_SH[pc] * 1.25 * fr
        # lancamentos
        if m >= pd.Period("2025-03", "M"):
            ramp = min(1, (mi - mi_("2025-03") + 1) / 8)
            sh = np.where(pc == si, .07 * ramp * fator_rec[gap], sh)
        if m >= pd.Period("2025-06", "M"):
            ramp = min(1, (mi - mi_("2025-06") + 1) / 6)
            sh = np.where(pc == zi, ramp * np.where(sampled_ever[pm], .22, .11), sh)       # M4
        sh = np.clip(sh, 0, .9)
        zp = rng.binomial(tot, sh)
        resto = tot - zp
        dcb_sh = np.array([.35 if "G" in MOLS[c][4] else .05 for c in pc])
        dcb = rng.binomial(resto, dcb_sh)
        rest2 = resto - dcb
        np.add.at(ZP_RX, (reg_p, pc, mi), zp); np.add.at(RX_ALL, (reg_p, pc, mi), tot)
        out.append((mi, zp, dcb, rest2))
    return pm, pc, out, ZP_RX, RX_ALL
RX_PM, RX_PC, RX_OUT, ZP_RX, RX_ALL = prescricao()

# indice de prescricao ZP por regional x classe (base: media de 2024), aplicado a marcas e similares
_mc = np.array([CLS_IDX[MOLS[i][1]] for i in range(len(MOLS))])
_ok = np.array([m not in ("Sitagliptina", "Empagliflozina + metformina") for m in MOL_LIST])
ZP_RX_C = np.zeros((len(REG_LIST), len(CLASSES), NM))
for i in np.where(_ok)[0]: ZP_RX_C[:, _mc[i], :] += ZP_RX[:, i, :]
_base = ZP_RX_C[:, :, :12].mean(axis=2, keepdims=True)
RX_IDX_C = np.clip(np.where(_base > 0, ZP_RX_C / np.maximum(_base, 1e-9) / TREND[None, None, :], 1.0), .5, 2.0)
_sm = RX_IDX_C.copy()                                   # media movel de 3 meses (efeito defasado na venda)
for k in range(2, NM): _sm[:, :, k] = RX_IDX_C[:, :, k - 2:k + 1].mean(axis=2)
RX_IDX_C = _sm / _sm[:, :, :12].mean(axis=2, keepdims=True)

if __name__ == "__main__":
    n = sum(int(((o[1] > 0).sum() + (o[2] > 0).sum() + (o[3] > 0).sum())) for o in RX_OUT)
    print("pares", len(RX_PM), "linhas estimadas", n)
    c = CLS_IDX["CARD"]
    for r in REG_LIST: print(r, RX_IDX_C[REG_IDX[r], c, ::2].round(2))
