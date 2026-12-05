# -*- coding: utf-8 -*-
"""Parte 2: forca de campo (Workday) e CRM de visitacao (Veeva)."""
from p1_base import *

INI = pd.Timestamp("2024-01-01"); FIM = pd.Timestamp("2026-12-31")
SNAPS = [pd.Timestamp("2026-09-30"), pd.Timestamp("2026-10-31"), pd.Timestamp("2026-11-30"), pd.Timestamp("2026-12-31")]
MESES_P2 = [pd.Period(x, "M") for x in ("2026-03", "2026-05", "2026-07", "2026-08")]   # headcount reportado errado (P2)

# ---------------------------------------------------------------- posicoes
def monta_posicoes():
    rows = [dict(pos="P0001", cargo="Diretor Comercial", regional="", distrito="", setor="", nivel="Director")]
    k = 2
    KAM_REG = ["R1", "R1", "R2", "R3", "R4", "R6"]
    for r in REGIONAIS:
        rows.append(dict(pos=f"P{k:04d}", cargo="Gerente Regional de Vendas", regional=r, distrito="", setor="", nivel="Director")); k += 1
    for r in KAM_REG:
        rows.append(dict(pos=f"P{k:04d}", cargo="Key Account Manager", regional=r, distrito="", setor="", nivel="Individual Contributor")); k += 1
    for _, d in DISTRITOS.iterrows():
        rows.append(dict(pos=f"P{k:04d}", cargo="Gerente Distrital", regional=d.regional, distrito=d.distrito, setor="", nivel="Manager")); k += 1
    for _, s in SETORES.iterrows():
        cargo = "Propagandista Vendedor" if s.tipo_setor == "Visitação médica" else "Representante de Trade"
        rows.append(dict(pos=f"P{k:04d}", cargo=cargo, regional=s.regional, distrito=s.distrito, setor=s.setor, nivel="Individual Contributor")); k += 1
    return pd.DataFrame(rows)

POS = monta_posicoes()

TAXA_VOL = {"Propagandista Vendedor": .16, "Representante de Trade": .18, "Gerente Distrital": .08,
            "Gerente Regional de Vendas": .06, "Key Account Manager": .08, "Diretor Comercial": 0.0}
MOTIVOS_VOL = ["Voluntary > Better Compensation", "Voluntary > Career Opportunity", "Voluntary > Personal Reasons",
               "Voluntary > Relocation", "Voluntary > Workload / Targets"]
MOTIVOS_INV = ["Involuntary > Performance", "Involuntary > Restructuring", "Involuntary > Misconduct"]

def mensal(a): return 1 - (1 - a) ** (1 / 12)

def simula_people():
    """Simula ocupantes, desligamentos, vagas, promocoes e transferencias, dia a dia por mes."""
    emp = []        # trabalhadores
    eventos = []    # promocoes e transferencias
    reqs = []       # requisicoes de vaga
    ocup = []       # (pos, emp, ini, fim) intervalos de ocupacao
    eid = [100000]
    def novo_emp(pos_id, hire, perf=None, gen=None):
        eid[0] += int(rng.integers(1, 9))
        g = gen if gen is not None else rng.choice(["M", "F"])
        _, pn, sn = nomes(1, np.array([g]))
        e = dict(Employee_ID=str(eid[0]), genero=g, nome=f"{pn[0]} {sn[0]}", hire=hire, term=pd.NaT, cat="", motivo="",
                 perf=perf if perf is not None else float(np.clip(rng.normal(3.1, .85), 1, 5)), pos=pos_id)
        emp.append(e); return e
    estado = {}   # pos -> dict(emp=..., desde=..., vaga_ate=None, req=None)
    for _, p in POS.iterrows():
        hire = INI - pd.Timedelta(days=int(rng.integers(90, 5500)))
        e = novo_emp(p.pos, hire)
        estado[p.pos] = dict(emp=e, desde=INI, vaga_ate=None)
    posr = POS.set_index("pos")
    req_seq = [0]
    def abre_vaga(pos, data, motivo="Replacement"):
        p = posr.loc[pos]
        ne_2026 = (p.regional == "R6") and (p.cargo == "Propagandista Vendedor") and (data >= pd.Timestamp("2026-03-01"))
        dias = int(np.clip(rng.normal(75, 10), 55, 95)) if ne_2026 else int(np.clip(rng.normal(40, 12), 15, 75))
        req_seq[0] += 1
        r = dict(Job_Requisition_ID=f"REQ-{data.year}-{req_seq[0]:04d}", pos=pos, inicio=data, preenchida=data + pd.Timedelta(days=dias),
                 hiring_reason=motivo, filled_by="")
        reqs.append(r)
        estado[pos] = dict(emp=None, desde=data, vaga_ate=r["preenchida"], req=r)
    for m in MESES:
        ini_m, fim_m = m.start_time, m.end_time.normalize()
        # 1) preencher vagas que vencem neste mes
        for pos, st in list(estado.items()):
            if st["emp"] is None and st["vaga_ate"] is not None and st["vaga_ate"] <= fim_m:
                p = posr.loc[pos]; data = st["vaga_ate"]
                r = st["req"]
                # gerente distrital: 60% promocao interna de propagandista do distrito
                if p.cargo == "Gerente Distrital" and rng.random() < .6:
                    cands = [q for q, s2 in estado.items() if s2["emp"] is not None and posr.loc[q].distrito == p.distrito
                             and posr.loc[q].cargo == "Propagandista Vendedor" and s2["emp"]["perf"] >= 3]
                    if cands:
                        q = cands[int(rng.integers(len(cands)))]; e = estado[q]["emp"]
                        ocup.append((q, e["Employee_ID"], estado[q]["desde"], data - pd.Timedelta(days=1)))
                        eventos.append(dict(Employee_ID=e["Employee_ID"], tipo="Promotion", data=data, de=q, para=pos))
                        e["pos"] = pos; r["filled_by"] = e["Employee_ID"]
                        estado[pos] = dict(emp=e, desde=data, vaga_ate=None)
                        abre_vaga(q, data, "Replacement - internal promotion")
                        continue
                # propagandista: 10% transferencia de outro setor da regional
                if p.cargo == "Propagandista Vendedor" and rng.random() < .1:
                    cands = [q for q, s2 in estado.items() if s2["emp"] is not None and q != pos and posr.loc[q].regional == p.regional
                             and posr.loc[q].cargo == "Propagandista Vendedor"]
                    if cands:
                        q = cands[int(rng.integers(len(cands)))]; e = estado[q]["emp"]
                        ocup.append((q, e["Employee_ID"], estado[q]["desde"], data - pd.Timedelta(days=1)))
                        eventos.append(dict(Employee_ID=e["Employee_ID"], tipo="Transfer", data=data, de=q, para=pos))
                        e["pos"] = pos; r["filled_by"] = e["Employee_ID"]
                        estado[pos] = dict(emp=e, desde=data, vaga_ate=None)
                        abre_vaga(q, data, "Replacement - transfer")
                        continue
                e = novo_emp(pos, data)
                r["filled_by"] = e["Employee_ID"]
                estado[pos] = dict(emp=e, desde=data, vaga_ate=None)
        # 2) desligamentos do mes
        saidas = []
        for pos, st in estado.items():
            e = st["emp"]
            if e is None: continue
            p = posr.loc[pos]
            a = TAXA_VOL[p.cargo]
            ne = p.regional == "R6" and p.cargo == "Propagandista Vendedor" and m >= pd.Period("2026-03", "M")
            if ne: a = .36
            pv = mensal(a)
            if ne: pv *= 1.8 if e["perf"] >= 3.6 else .75
            pi = mensal(.05) if p.cargo != "Diretor Comercial" else 0
            u = rng.random()
            if u < pv: saidas.append((pos, "vol"))
            elif u < pv + pi: saidas.append((pos, "inv"))
        if m in MESES_P2:   # garante desligamentos no ultimo dia (headcount reportado nao abate)
            extra = 3 - sum(1 for _ in saidas)
            ativos = [q for q, s2 in estado.items() if s2["emp"] is not None and q not in [x[0] for x in saidas]
                      and posr.loc[q].cargo in ("Propagandista Vendedor", "Representante de Trade")]
            for q in rng.choice(ativos, size=max(extra, 0), replace=False): saidas.append((q, "vol"))
        ultimo_dia_forcado = set()
        if m in MESES_P2:
            for q, _ in saidas[:3]: ultimo_dia_forcado.add(q)
        for pos, tipo in saidas:
            st = estado[pos]; e = st["emp"]
            data = fim_m if pos in ultimo_dia_forcado else ini_m + pd.Timedelta(days=int(rng.integers(0, m.days_in_month)))
            if data < st["desde"]: data = st["desde"] + pd.Timedelta(days=1)
            if data > fim_m: continue
            e["term"] = data
            p = posr.loc[pos]
            if tipo == "vol":
                e["cat"] = "Terminate Employee > Voluntary"
                ne = p.regional == "R6" and m >= pd.Period("2026-03", "M")
                w = np.array([.45, .2, .15, .05, .15]) if ne else np.array([.25, .3, .25, .1, .1])
                e["motivo"] = rng.choice(MOTIVOS_VOL, p=w)
            else:
                e["cat"] = "Terminate Employee > Involuntary"; e["motivo"] = rng.choice(MOTIVOS_INV, p=[.6, .3, .1])
            ocup.append((pos, e["Employee_ID"], st["desde"], data))
            abre_vaga(pos, data + pd.Timedelta(days=1))
    for pos, st in estado.items():
        if st["emp"] is not None: ocup.append((pos, st["emp"]["Employee_ID"], st["desde"], FIM))
    E = pd.DataFrame(emp); OC = pd.DataFrame(ocup, columns=["pos", "Employee_ID", "ini", "fim"])
    EV = pd.DataFrame(eventos); RQ = pd.DataFrame(reqs)
    return E, OC, EV, RQ

EMP, OCUP, EVENTOS, REQS = simula_people()
POSR = POS.set_index("pos")

# P3: 6 desligamentos sem motivo
_idx = EMP.index[(EMP.term.notna()) & (EMP.term < pd.Timestamp("2026-09-01"))]
P3_SEM_MOTIVO = list(rng.choice(_idx, 6, replace=False))
EMP.loc[P3_SEM_MOTIVO, ["cat", "motivo"]] = ""

def ocupante(pos, data):
    o = OCUP[(OCUP.pos == pos) & (OCUP.ini <= data) & (OCUP.fim >= data)]
    return None if o.empty else o.Employee_ID.iloc[0]

if __name__ == "__main__":
    print("trabalhadores", len(EMP), "ocupacoes", len(OCUP), "eventos", EVENTOS.tipo.value_counts().to_dict(), "vagas", len(REQS))
    t = EMP.merge(POS[["pos", "cargo", "regional"]], on="pos")
    t["ano"] = t.term.dt.year
    print(t[t.term.notna()].groupby(["regional", "ano"]).size().unstack())
