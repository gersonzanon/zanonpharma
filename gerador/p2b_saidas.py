# -*- coding: utf-8 -*-
"""Parte 2b: tabelas Workday e Veeva a partir da simulacao."""
from p2_people_crm import *

def fmt_d(s): return pd.to_datetime(s).dt.strftime("%Y-%m-%d")

# ================================================================ WORKDAY
JOB = {"Propagandista Vendedor": ("Vendas - Força de Campo", "Propagandista Vendedor"),
       "Representante de Trade": ("Vendas - Trade Marketing", "Representante de Trade"),
       "Gerente Distrital": ("Vendas - Gestão", "Gerente Distrital de Vendas"),
       "Gerente Regional de Vendas": ("Vendas - Gestão", "Gerente Regional de Vendas"),
       "Key Account Manager": ("Vendas - Key Accounts", "Key Account Manager"),
       "Diretor Comercial": ("Vendas - Gestão", "Diretor Comercial")}

def centro_custo(p):
    if p.cargo == "Diretor Comercial": return "CC-DIR-COM Diretoria Comercial"
    if p.cargo == "Gerente Regional de Vendas": return f"CC-{REGIONAIS[p.regional][0]}-GER Gestão Regional {REGIONAIS[p.regional][1]}"
    if p.cargo == "Key Account Manager": return "CC-KAM-RED Key Accounts Redes"
    d = p.distrito.replace("-", "")
    if p.cargo == "Representante de Trade": return f"CC-{d}-TRD Trade Marketing {p.distrito}"
    return f"CC-{d}-VIS Visitação Médica {p.distrito}"
POS["cost_center"] = POS.apply(centro_custo, axis=1)
POSR = POS.set_index("pos")

def pos_superior(pos):
    p = POSR.loc[pos]
    if p.cargo in ("Propagandista Vendedor", "Representante de Trade"):
        return POS[(POS.cargo == "Gerente Distrital") & (POS.distrito == p.distrito)].pos.iloc[0]
    if p.cargo in ("Gerente Distrital", "Key Account Manager"):
        return POS[(POS.cargo == "Gerente Regional de Vendas") & (POS.regional == p.regional)].pos.iloc[0]
    if p.cargo == "Gerente Regional de Vendas": return "P0001"
    return None

EMPI = EMP.set_index("Employee_ID")

def pos_na_data(eid, data):
    o = OCUP[(OCUP.Employee_ID == eid) & (OCUP.ini <= data)].sort_values("ini")
    return o.pos.iloc[-1] if len(o) else EMPI.loc[eid, "pos"]

def gestor(pos, data):
    sup = pos_superior(pos)
    while sup is not None:
        e = ocupante(sup, data)
        if e is not None: return e
        sup = pos_superior(sup)
    return ""

def local_pos(p):
    if p.distrito:
        c = PDV[PDV.distrito == p.distrito].cidade.mode().iloc[0]; uf = CID[CID.cidade == c].uf.iloc[0]
    elif p.regional:
        c = CID[CID.regional == p.regional].sort_values("peso").cidade.iloc[-1]; uf = CID[CID.cidade == c].uf.iloc[0]
    else: c, uf = "Indaiatuba", "SP"
    return f"{c} - {uf}"
POS["location"] = POS.apply(local_pos, axis=1)
POSR = POS.set_index("pos")

def worker_report(snap):
    rows = []
    for _, e in EMP.iterrows():
        if e.hire > snap: continue
        term = e.term if pd.notna(e.term) and e.term <= snap else pd.NaT
        ref = term if pd.notna(term) else snap
        pos = pos_na_data(e.Employee_ID, ref); p = POSR.loc[pos]
        mgr = gestor(pos, ref)
        mgr_nome = EMPI.loc[mgr, "nome"] if mgr else ""
        if p.cargo in ("Propagandista Vendedor", "Representante de Trade"): org = f"Distrito {p.distrito} ({mgr_nome})"
        elif p.cargo == "Gerente Distrital": org = f"Regional {REGIONAIS[p.regional][1]} ({mgr_nome})"
        elif p.cargo in ("Gerente Regional de Vendas", "Key Account Manager"): org = f"Diretoria Comercial ({mgr_nome})"
        else: org = "Presidência"
        fam, prof = JOB[p.cargo]
        rows.append(dict(Employee_ID=e.Employee_ID, Legal_Name=e.nome, Company="ZanonPharma S.A.", Location=p.location,
                         Supervisory_Organization=org, Manager_ID=mgr, Position_ID=pos, Cost_Center=p.cost_center,
                         Job_Family=fam, Job_Profile=prof, Management_Level=p.nivel, Worker_Type="Employee",
                         Time_Type="Full time", Gender="Male" if e.genero == "M" else "Female",
                         Hire_Date=e.hire.strftime("%Y-%m-%d"),
                         Termination_Date=term.strftime("%Y-%m-%d") if pd.notna(term) else "",
                         Termination_Category=e["cat"] if pd.notna(term) else "",
                         Primary_Termination_Reason=e.motivo if pd.notna(term) else ""))
    df = pd.DataFrame(rows)
    return df

WORKER = {s: worker_report(s) for s in SNAPS}
# P3: 3 trabalhadores duplicados no relatorio (linha repetida)
P3_DUP = list(rng.choice(WORKER[SNAPS[0]].Employee_ID.values, 3, replace=False))
for s in SNAPS:
    w = WORKER[s]; WORKER[s] = pd.concat([w, w[w.Employee_ID.isin(P3_DUP)]]).sort_values("Employee_ID").reset_index(drop=True)

# movimentacoes
def job_changes():
    rows = []
    for _, ev in EVENTOS.iterrows():
        a, b = POSR.loc[ev.de], POSR.loc[ev.para]
        rows.append(dict(Employee_ID=ev.Employee_ID, Business_Process_Type=ev.tipo, Effective_Date=ev.data.strftime("%Y-%m-%d"),
                         Prior_Job_Profile=JOB[a.cargo][1], New_Job_Profile=JOB[b.cargo][1],
                         Prior_Position_ID=ev.de, New_Position_ID=ev.para,
                         Prior_Supervisory_Organization=f"Distrito {a.distrito}" if a.distrito else a.regional,
                         New_Supervisory_Organization=f"Distrito {b.distrito}" if b.cargo != "Gerente Distrital" else f"Regional {REGIONAIS[b.regional][1]}"))
    return pd.DataFrame(rows)
JOBCHG = job_changes()

# desempenho (ciclos 2024 e 2025)
RAT = {1: "1 - Unsatisfactory", 2: "2 - Needs Improvement", 3: "3 - Meets Expectations", 4: "4 - Exceeds Expectations", 5: "5 - Outstanding"}
def perf_cycle(ano):
    fim = pd.Timestamp(f"{ano}-12-31"); corte = pd.Timestamp(f"{ano}-10-01")
    ok = EMP[(EMP.hire < corte) & ((EMP.term.isna()) | (EMP.term > fim))]
    nota = np.clip(np.rint(ok.perf.values + rng.normal(0, .45, len(ok))), 1, 5).astype(int)
    rows = []
    for (_, e), n in zip(ok.iterrows(), nota):
        pos = pos_na_data(e.Employee_ID, fim)
        rows.append(dict(Employee_ID=e.Employee_ID, Review_Period=f"{ano} Annual Performance Review", Overall_Rating=RAT[n],
                         Manager_ID=gestor(pos, fim),
                         Completed_On=(pd.Timestamp(f"{ano + 1}-02-01") + pd.Timedelta(days=int(rng.integers(0, 26)))).strftime("%Y-%m-%d")))
    return pd.DataFrame(rows)
PERF = {2024: perf_cycle(2024), 2025: perf_cycle(2025)}

def requisitions(snap):
    rows = []
    for _, r in REQS[REQS.inicio <= snap].iterrows():
        p = POSR.loc[r.pos]; filled = r.preenchida <= snap
        rows.append(dict(Job_Requisition_ID=r.Job_Requisition_ID, Position_ID=r.pos,
                         Supervisory_Organization=f"Distrito {p.distrito}" if p.distrito else f"Regional {p.regional}",
                         Job_Profile=JOB[p.cargo][1], Location=p.location, Hiring_Reason=r.hiring_reason,
                         Recruiting_Start_Date=r.inicio.strftime("%Y-%m-%d"),
                         Filled_Date=r.preenchida.strftime("%Y-%m-%d") if filled else "",
                         Requisition_Status="Filled" if filled else "Open",
                         Filled_By_Employee_ID=r.filled_by if filled else ""))
    return pd.DataFrame(rows)
REQ_SNAP = {s: requisitions(s) for s in SNAPS}

# pesquisa de engajamento abr/2026
PERGUNTAS = [("Q1", "Tenho clareza do que se espera de mim no trabalho"), ("Q2", "Minha meta é alcançável"),
             ("Q3", "Tenho os recursos de que preciso para fazer meu trabalho"), ("Q4", "Meu gestor me apoia no dia a dia"),
             ("Q5", "Vejo um caminho de carreira para mim na empresa"), ("Q6", "Minha remuneração é justa"),
             ("Q7", "Pretendo estar na empresa daqui a um ano"),
             ("ENPS", "De 0 a 10, quanto você recomendaria a ZanonPharma como um lugar para trabalhar?")]
def survey():
    d = pd.Timestamp("2026-04-15")
    at = EMP[(EMP.hire <= d) & ((EMP.term.isna()) | (EMP.term > d))]
    resp = at[rng.random(len(at)) < .78]
    rows = []; rid = 0
    for _, e in resp.iterrows():
        rid += 1; p = POSR.loc[pos_na_data(e.Employee_ID, d)]
        ne = p.regional == "R6"
        base = 3.7 + .25 * (e.perf - 3)
        for q, _ in PERGUNTAS[:-1]:
            adj = {"Q2": -1.0 if ne else 0, "Q6": -.5 if ne else 0, "Q7": -.6 if ne else 0, "Q5": -.2 if ne else 0}.get(q, 0)
            s = int(np.clip(np.rint(rng.normal(base + adj, .8)), 1, 5))
            rows.append(dict(Response_ID=f"R{rid:05d}", Employee_ID=e.Employee_ID, Survey="Pesquisa de Engajamento 2026",
                             Response_Date=(d + pd.Timedelta(days=int(rng.integers(0, 12)))).strftime("%Y-%m-%d"), Question_ID=q, Score=s))
        en = int(np.clip(np.rint(rng.normal(7.6 - (1.6 if ne else 0), 1.8)), 0, 10))
        rows.append(dict(Response_ID=f"R{rid:05d}", Employee_ID=e.Employee_ID, Survey="Pesquisa de Engajamento 2026",
                         Response_Date=rows[-1]["Response_Date"], Question_ID="ENPS", Score=en))
    return pd.DataFrame(rows)
SURVEY = survey()
SURVEY_Q = pd.DataFrame([dict(Question_ID=q, Question_Text=t, Scale="1-5 (Likert)" if q != "ENPS" else "0-10") for q, t in PERGUNTAS])

# headcount reportado pelo RH (P2)
def headcount_reportado():
    rows = []; calc = []
    for m in MESES:
        fim = m.end_time.normalize()
        for pos in POS.pos:
            p = POSR.loc[pos]
            for _, o in OCUP[(OCUP.pos == pos) & (OCUP.ini <= fim) & (OCUP.fim >= fim)].iterrows():
                e = EMPI.loc[o.Employee_ID]
                saiu_hoje = pd.notna(e.term) and e.term == fim
                calc.append(dict(mes=m, regional=p.regional or "R0", cargo=JOB[p.cargo][1], conta_calc=0 if saiu_hoje else 1,
                                 conta_rep=1 if (saiu_hoje and m in MESES_P2) else (0 if saiu_hoje else 1)))
    c = pd.DataFrame(calc).groupby(["mes", "regional", "cargo"], as_index=False)[["conta_calc", "conta_rep"]].sum()
    c["regional_nome"] = c.regional.map({k: v[1] for k, v in REGIONAIS.items()}).fillna("Diretoria")
    return c
HC = headcount_reportado()

# ================================================================ VEEVA CRM
# Territorios
def territorios():
    rows = []
    for r, (ab, nome) in REGIONAIS.items(): rows.append(dict(DeveloperName=f"REG-{ab}", Name=f"Regional {nome}", Parent="", tipo="Regional"))
    for _, d in DISTRITOS.iterrows():
        rows.append(dict(DeveloperName=f"DIS-{d.distrito.replace('-', '')}", Name=f"Distrito {d.distrito}",
                         Parent=f"REG-{REGIONAIS[d.regional][0]}", tipo="Distrito"))
    for _, s in SETORES.iterrows():
        rows.append(dict(DeveloperName=s.setor, Name=f"Setor {s.setor}", Parent=f"DIS-{s.distrito.replace('-', '')}",
                         tipo="Visitação médica" if s.tipo_setor == "Visitação médica" else "Trade"))
    for i, r in enumerate(["R1", "R1", "R2", "R3", "R4", "R6"], 1):
        rows.append(dict(DeveloperName=f"KAM-{i:02d}", Name=f"Key Accounts {i:02d}", Parent=f"REG-{REGIONAIS[r][0]}", tipo="Key Account"))
    t = pd.DataFrame(rows); t["Id"] = sfid("0MI", np.arange(1, len(t) + 1))
    idm = dict(zip(t.DeveloperName, t.Id))
    t["ParentTerritory2Id"] = t.Parent.map(idm).fillna("")
    return t
TERR = territorios(); TERR_ID = dict(zip(TERR.DeveloperName, TERR.Id))

def terr_da_pos(p, pos):
    if p.setor: return p.setor
    if p.cargo == "Gerente Distrital": return f"DIS-{p.distrito.replace('-', '')}"
    if p.cargo == "Gerente Regional de Vendas": return f"REG-{REGIONAIS[p.regional][0]}"
    if p.cargo == "Key Account Manager":
        kams = POS[POS.cargo == "Key Account Manager"].pos.tolist(); return f"KAM-{kams.index(pos) + 1:02d}"
    return None

# Usuarios
USR = EMP[["Employee_ID", "nome", "hire", "term", "pos"]].copy()
USR["Id"] = sfid("005", np.arange(1, len(USR) + 1))
USR_ID = dict(zip(USR.Employee_ID, USR.Id))
def usuarios(snap):
    u = USR[USR.hire <= snap].copy()
    u["Username"] = [sem_acento(n).lower().replace(" ", ".") + f"{i % 97}@zanonpharma.com.br.crm" for i, n in zip(range(len(u)), u.nome)]
    u["Title"] = [JOB[POSR.loc[p].cargo][1] for p in u.pos]
    u["IsActive"] = np.where(u.term.notna() & (u.term <= snap), "false", "true")
    return pd.DataFrame(dict(Id=u.Id, Username=u.Username, Name=u.nome, EmployeeNumber=u.Employee_ID, Title=u.Title,
                             IsActive=u.IsActive, CreatedDate=u.hire.dt.strftime("%Y-%m-%dT11:00:00.000Z"),
                             LastModifiedDate=np.where(u.term.notna() & (u.term <= snap),
                                                       u.term.dt.strftime("%Y-%m-%dT21:00:00.000Z"),
                                                       u.hire.dt.strftime("%Y-%m-%dT11:00:00.000Z"))))
def user_territory():
    rows = []
    for _, o in OCUP.iterrows():
        p = POSR.loc[o.pos]; t = terr_da_pos(p, o.pos)
        if t is None: continue
        rows.append(dict(UserId=USR_ID[o.Employee_ID], Territory2Id=TERR_ID[t], RoleInTerritory2="Gerente" if "Gerente" in p.cargo else "Representante",
                         ZP_Data_Inicio__c=o.ini.strftime("%Y-%m-%d"), ZP_Data_Fim__c="" if o.fim >= FIM else o.fim.strftime("%Y-%m-%d"),
                         _ini=o.ini, _fim=o.fim))
    u = pd.DataFrame(rows); u.insert(0, "Id", sfid("0R0", np.arange(1, len(u) + 1)))
    return u
UTA = user_territory()

# Contas (medicos e farmacias), enderecos e alinhamento a territorio
P_I5 = rng.choice(MED.med_id.values, 25, replace=False)   # medicos duplicados no CRM
def contas():
    m = MED.copy()
    m["Id"] = sfid("001", m.med_id.values + 1)
    dup = m[m.med_id.isin(P_I5)].copy()
    dup["Id"] = sfid("001", np.arange(900001, 900001 + len(dup)))
    dup["primeiro_nome"] = [sem_acento(x) for x in dup.primeiro_nome]
    dup["sobrenome"] = [s.split()[0] for s in dup.sobrenome]
    dup["dup_de"] = m.set_index("med_id").loc[dup.med_id, "Id"].values
    m["dup_de"] = ""
    mm = pd.concat([m, dup], ignore_index=True)
    cri = pd.Timestamp("2018-01-01") + pd.to_timedelta(rng.integers(0, 2700, len(mm)), unit="D")
    hcp = pd.DataFrame(dict(Id=mm.Id, RecordType_DeveloperName="Professional_vod", Name=(("Dr. " if True else "") + mm.primeiro_nome + " " + mm.sobrenome),
                            FirstName=mm.primeiro_nome, LastName=mm.sobrenome, IsPersonAccount="true",
                            Specialty_1_vod__c=mm.especialidade, Credentials_vod__c="CRM",
                            ZP_CRM_Numero__c=mm.crm.astype(str), ZP_CRM_UF__c=mm.uf, ZP_Decil_Potencial__c=mm.decil.astype(str),
                            ZP_CNPJ__c="", ZP_Tipo_PDV__c="", ZP_Rede__c="", ZP_Cluster__c="", ZP_Fornecedor_Principal__c="",
                            External_ID_vod__c=["HCP-" + str(i) for i in mm.med_id],
                            CreatedDate=cri.strftime("%Y-%m-%dT12:00:00.000Z"), LastModifiedDate=cri.strftime("%Y-%m-%dT12:00:00.000Z")))
    hcp.loc[mm.dup_de != "", "External_ID_vod__c"] = ""
    hcp["Name"] = np.where(mm.genero == "F", "Dra. ", "Dr. ") + mm.primeiro_nome + " " + mm.sobrenome
    kun = dict(zip(CLI.codigo, CLI.KUNNR))
    p = PDV.copy(); p["Id"] = sfid("001", p.pdv_id.values + 500001)
    cri = pd.Timestamp("2016-01-01") + pd.to_timedelta(rng.integers(0, 3000, len(p)), unit="D")
    ph = pd.DataFrame(dict(Id=p.Id, RecordType_DeveloperName="Pharmacy_vod", Name=p.nome, FirstName="", LastName="", IsPersonAccount="false",
                           Specialty_1_vod__c="", Credentials_vod__c="", ZP_CRM_Numero__c="", ZP_CRM_UF__c="", ZP_Decil_Potencial__c="",
                           ZP_CNPJ__c=p.CNPJ, ZP_Tipo_PDV__c=p.tipo, ZP_Rede__c=np.where(p.rede != "", p.rede, p.assoc),
                           ZP_Cluster__c=p.cluster, ZP_Fornecedor_Principal__c=p.fornecedor.map(kun),
                           External_ID_vod__c=["PDV-" + c for c in p.CNPJ],
                           CreatedDate=cri.strftime("%Y-%m-%dT12:00:00.000Z"), LastModifiedDate=cri.strftime("%Y-%m-%dT12:00:00.000Z")))
    acc = pd.concat([hcp, ph], ignore_index=True)
    # enderecos
    ruas = ["Rua das Flores", "Avenida Brasil", "Rua São Paulo", "Rua XV de Novembro", "Avenida Getúlio Vargas", "Rua Sete de Setembro",
            "Rua Rio Branco", "Avenida Independência", "Rua Tiradentes", "Rua Santos Dumont", "Avenida Paulista", "Rua Marechal Deodoro"]
    cid = pd.concat([mm[["cidade", "uf", "regiao_auditoria"]], p[["cidade", "uf", "regiao_auditoria"]]], ignore_index=True)
    ad = pd.DataFrame(dict(Id=sfid("a0B", np.arange(1, len(acc) + 1)), Account_vod__c=acc.Id,
                           Name=[f"{rng.choice(ruas)}, {rng.integers(10, 3000)}" for _ in range(len(acc))],
                           City_vod__c=cid.cidade, State_vod__c=cid.uf, Zip_vod__c=[f"{rng.integers(10000, 99999)}-{rng.integers(0, 999):03d}" for _ in range(len(acc))],
                           Brick_vod__c=cid.regiao_auditoria, Primary_vod__c="true"))
    setor = pd.concat([mm.setor, p.setor], ignore_index=True)
    atl = pd.DataFrame(dict(Id=sfid("a1T", np.arange(1, len(acc) + 1)), Account_vod__c=acc.Id, Territory_vod__c=";" + setor + ";"))
    return acc, ad, atl, mm, p
ACC, ADDR, ATL, MEDC, PDVC = contas()
MED_ID = dict(zip(MED.med_id, sfid("001", MED.med_id.values + 1)))
DUP_ID = dict(zip(MEDC[MEDC.dup_de != ""].med_id, MEDC[MEDC.dup_de != ""].Id))
PDV_SF = dict(zip(PDV.pdv_id, sfid("001", PDV.pdv_id.values + 500001)))

# Produtos do CRM (detalhe e amostra): marcas, similares e genericos-chave
def produtos_crm():
    d = PROD[PROD.categoria.isin(["M", "S"]) | PROD.molecula.isin(["Losartana potássica", "Atorvastatina cálcica", "Sitagliptina", "Metformina"])].copy()
    d = d.drop_duplicates("nome_comercial")
    rows = []
    for _, x in d.iterrows():
        nome = x.nome_comercial if x.categoria != "G" else f"{x.molecula} ZanonPharma"
        rows.append(dict(Name=nome, Product_Type_vod__c="Detail", External_ID_vod__c=x.MATNR, Therapeutic_Class_vod__c=CLASSES[x.classe], classe=x.classe, MATNR=x.MATNR))
        if x.categoria in ("M", "S"):
            rows.append(dict(Name=f"{nome} - Amostra", Product_Type_vod__c="Sample", External_ID_vod__c=x.MATNR + "-AM", Therapeutic_Class_vod__c=CLASSES[x.classe], classe=x.classe, MATNR=x.MATNR))
    t = pd.DataFrame(rows); t.insert(0, "Id", sfid("a00", np.arange(1, len(t) + 1)))
    t["Company_Product_vod__c"] = "true"
    return t
PCRM = produtos_crm()
DET = PCRM[PCRM.Product_Type_vod__c == "Detail"].reset_index(drop=True)
AMO = PCRM[PCRM.Product_Type_vod__c == "Sample"].set_index("MATNR")

if __name__ == "__main__":
    for s, w in WORKER.items(): print(s.date(), len(w))
    print("perf", len(PERF[2024]), len(PERF[2025]), "survey", SURVEY.Response_ID.nunique(), "req", len(REQ_SNAP[SNAPS[-1]]))
    print(HC[(HC.conta_calc != HC.conta_rep)].groupby("mes")[["conta_calc", "conta_rep"]].sum())
    print("contas", len(ACC), "terr", len(TERR), "uta", len(UTA), "prod crm", len(PCRM))
    print(WORKER[SNAPS[0]].head(3).T)
