# -*- coding: utf-8 -*-
"""Parte 5: gabarito (valores reais das historias), dicionario de dados e manifesto."""
import glob, hashlib, re
from p4_escrita import *
from p5_dicionario import D

G = []
def gab(cod, dominio, titulo, onde, periodo, valor, encontrar, labs):
    G.append(dict(codigo=cod, dominio=dominio, titulo=titulo, onde_esta=onde, periodo=periodo, valor_esperado=valor,
                  o_que_deve_ser_encontrado=encontrar, labs=labs))
def br(x, d=1): return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
def pct(x, d=1): return br(100 * x, d) + "%"
DD = os.path.join(OUT, "dados")
def ler(padrao, sep=";", dec=","):
    fs = sorted(glob.glob(os.path.join(DD, "*", "*", padrao)) + glob.glob(os.path.join(DD, "lotes", "*", "*", padrao)))
    return pd.concat([pd.read_csv(f, sep=sep, decimal=dec, dtype={"CRM": str}) for f in fs], ignore_index=True)

# ------------------------------------------------------------------ ingestao
prev = prazo(mi_("2026-08"))
gab("I1", "Ingestão", "Arquivo de sell out entregue com atraso", "distribuidores/log_recebimento_sftp.csv (lote carga_inicial), arquivo sellout_DIST07_202608.csv",
    "Competência ago/2026", f"Prazo {prev.date()}; recebido 12 dias depois", "Monitor da ingestão aponta o arquivo fora do prazo (D+5 úteis) e o atraso em dias", "3, 15")
gab("I2", "Ingestão", "Mudança de layout do DIST12", "distribuidores/sellout_DIST12_AAAAMM.csv a partir de 202607 (lotes carga_inicial e lotes/2026-10 a 12)",
    "Jul a dez/2026", "Separador vírgula → ponto e vírgula; ano_mes AAAA-MM → DATA dd/mm/aaaa; ean → COD_BARRAS; decimal ponto → vírgula; 6 arquivos",
    "Arquivos vão para a quarentena; o agente descreve a mudança e sugere o ajuste do schema", "3, 15")
gab("I3", "Ingestão", "Arquivo reenviado com outro nome", "distribuidores/sellout_DIST03_202605_reenvio.csv (igual ao sellout_DIST03_202605.csv)",
    "Competência mai/2026", "Mesmo conteúdo (mesmo hash); não pode duplicar o sell out do DIST03 em mai/2026", "Deduplicação pelo conteúdo, não pelo nome", "3, 5, 15")
gab("I4", "Ingestão", "Farmácias sem cadastro e CNPJ inválido", "distribuidores/sellout_DIST07 e DIST11 (a partir de 202506); sellout_DIST11 (a partir de 202508)",
    "Jun/2025 em diante", f"40 CNPJs válidos que não existem no Veeva (20 no DIST07 e 20 no DIST11) e 15 CNPJs com dígito verificador inválido no DIST11: {', '.join(list(I4_INV.values())[:3])}...",
    "Expectations da silver marcam 'sem cadastro' (40) e 'CNPJ inválido' (15); linhas não são apagadas", "4, 5")
dups = MEDC[MEDC.dup_de != ""][["Id", "dup_de", "crm", "uf"]] if "MEDC" in globals() else None
gab("I5", "Ingestão", "Médicos duplicados no CRM", "crm/veeva_account.csv (Professional_vod)", "Cadastro", "25 contas com o mesmo CRM e UF de outra conta, nome sem acento e com um sobrenome só; External_ID_vod__c vazio; cerca de 15% das visitas desses médicos foram lançadas na duplicata",
    "Deduplicação por CRM + UF; visitas da duplicata somadas ao cadastro principal", "4, 19")
q_i6 = sum(int(SO[(PS == s) & (FORN[PP, mi] == "DIST18"), mi].sum()) for s in I6_SKUS for mi in range(mi_("2025-01"), NM))
gab("I6", "Ingestão", "EAN antigo sem de-para", "distribuidores/sellout_DIST18_AAAAMM.csv a partir de 202501", "Jan/2025 em diante",
    f"3 EANs que não existem no sap_material: {', '.join(I6_EAN.values())} (SKUs {', '.join(PI.MATNR.values[I6_SKUS])}); {br(q_i6, 0)} caixas sem produto",
    "Volume não atribuído a produto; o agente lista os EANs e sugere incluir no de-para", "4, 15")
aud = ler("auditoria_dispensacao_*.csv")
aud["PERIODO"] = aud.PERIODO.astype(str)
r5 = set(CID[CID.regional == "R5"].regiao_auditoria)
u = aud[aud.REGIAO_AUDITORIA.isin(r5)].groupby("PERIODO").UNIDADES.sum()
so_r5 = pd.Series([SO[PDV.regional.values[PP] == "R5", mi].sum() for mi in range(NM)], index=[m.strftime("%Y%m") for m in MESES])
gab("I7", "Ingestão", "Queda falsa na auditoria do Centro-Oeste e Norte", "auditorias/auditoria_dispensacao_202603.csv (regiões da regional R5)", "Mar/2026",
    f"Mercado auditado na R5: fev {br(u['202602'], 0)}, mar {br(u['202603'], 0)} ({pct(u['202603'] / u['202602'] - 1)}), abr {br(u['202604'], 0)}; sell out da ZanonPharma na R5 variou {pct(so_r5['202603'] / so_r5['202602'] - 1)} no mesmo mês",
    "Agente conclui que é problema da fonte (painel reduzido), e não queda de mercado; o share não muda", "9, 15")

# ------------------------------------------------------------------ comercial
f = FATU.copy()
f["sinal"] = np.select([f.FKART == "F2", f.FKART == "RE", f.FKART == "S1"], [1, -1, -1], 0)
f["liq"] = f.NETWR * f.sinal
real = f.groupby(["KUNNR", "mi"]).liq.sum()
meta = BPC_META[BPC_META.ACCOUNT == "VLR_META_LIQ"].copy()
meta["mi"] = meta.TIME.map(lambda t: MIDX[pd.Period(t.replace(".", "-"), "M")])
meta = meta.groupby(["CUSTOMER", "mi"]).SIGNEDDATA.sum()
reg_k = CLI.set_index("KUNNR").regional
def ating(reg, mis):
    ks = reg_k[reg_k == reg].index
    r = sum(real.get((k, m), 0) for k in ks for m in mis); mt = sum(meta.get((k, m), 0) for k in ks for m in mis)
    return r, mt
mis = C1_M
r4, m4 = ating("R4", mis)
pampa_k = CLI.set_index("codigo").loc["REDE04", "KUNNR"]
rp = sum(real.get((pampa_k, m), 0) for m in mis); mp = sum(meta.get((pampa_k, m), 0) for m in mis)
outras = {r: ating(r, mis) for r in ["R1", "R2", "R3", "R5", "R6"]}
gab("C1", "Comercial", "Sul abaixo da meta", "sap_faturamento + bpc_meta_vendas_2026; sellout_REDE04", "Jun a ago/2026",
    f"Atingimento da R4 Sul: {pct(r4 / m4)} (gap de R$ {br((r4 - m4) / 1e6)} mi); Rede Pampa (REDE04): {pct(rp / mp)} da meta; {len(C1_SKUS)} SKUs (marcas, similares e MIP) zerados nas lojas Pampa e genéricos das mesmas moléculas +15%; demais regionais entre {pct(min(a / b for a, b in outras.values()))} e {pct(max(a / b for a, b in outras.values()))}",
    "Analista de meta atribui o gap ao cliente Rede Pampa (descontinuação de mix) e ao efeito mix para genéricos de menor preço", "7, 16")
los_m = PI.MATNR.values[LOS]
pp = PED[(PED.MATNR.isin(los_m)) & (PED.mi.isin(C2_MESES)) & (PED.KUNNR.isin(CLI[CLI.regional.isin(["R3", "R6"])].KUNNR))]
a_l = aud[(aud.MOLECULA == "Losartana potássica")]
regs_c2 = set(CID[CID.regional.isin(["R3", "R6"])].regiao_auditoria)
def share(df, per, regs=None, lab="ZanonPharma"):
    d = df[df.PERIODO == per]
    if regs is not None: d = d[d.REGIAO_AUDITORIA.isin(regs)]
    return d[d.LABORATORIO == lab].UNIDADES.sum() / d.UNIDADES.sum()
gab("C2", "Comercial", "Falta de losartana genérica no Nordeste e Sudeste", "sap_pedidos (KWMENG × BMENG, ABGRU = Z1), sellout, auditoria_dispensacao", "Abr a set/2026",
    f"Atendimento dos pedidos de losartana genérica de clientes R3/R6 em abr–mai/2026: {pct(pp.BMENG.sum() / pp.KWMENG.sum())} ({br(pp.KWMENG.sum() - pp.BMENG.sum(), 0)} caixas cortadas); share ZanonPharma na losartana (R3+R6): mar {pct(share(a_l, '202603', regs_c2))}, mai {pct(share(a_l, '202605', regs_c2))}, set {pct(share(a_l, '202609', regs_c2))}; Genéricos Alfa: mar {pct(share(a_l, '202603', regs_c2, 'Genéricos Alfa'))}, mai {pct(share(a_l, '202605', regs_c2, 'Genéricos Alfa'))}",
    "Corte de pedido por falta de estoque, ruptura no PDV (mix mínimo) e perda de share para a Genéricos Alfa, com recuperação lenta", "9, 10, 16")
d5 = SUP_IDX["DIST05"]
cov = STK[d5].sum(axis=0) / np.maximum(SO_SUP[d5].sum(axis=0), 1) * 30
si5 = SI[d5].sum(axis=0)
gab("C3", "Comercial", "Sell in empurrado no fim dos trimestres (DIST05)", "sap_faturamento (KUNNR do DIST05), sellout_DIST05, estoque_DIST05", "2025 e jan/2026",
    f"Cobertura do DIST05: dez/2024 {br(cov[mi_('2024-12')], 0)} dias, dez/2025 {br(cov[mi_('2025-12')], 0)} dias; sell in jan/2026 {pct(si5[mi_('2026-01')] / si5[mi_('2025-12')] - 1)} contra dez/2025 e {pct(si5[mi_('2026-01')] / si5[mi_('2025-01')] - 1)} contra jan/2025; nos meses de fim de trimestre de 2025, cerca de 75% do sell in do mês cai nos dois últimos pedidos",
    "Sell in maior que sell out com cobertura subindo, seguido de queda forte de compra", "8, 16")
resp = CLS_P == CLS_IDX["RESP"]
pico = {a: SO[resp][:, [mi_(f"{a}-05"), mi_(f"{a}-06")]].sum() / SO[resp][:, [mi_(f"{a}-02"), mi_(f"{a}-03")]].sum() - 1 for a in (2024, 2025, 2026)}
gab("C4", "Comercial", "Sazonalidade respiratória mais forte em 2025", "sellout e auditoria_dispensacao (classe Respiratório)", "Abr a jul de cada ano",
    f"Sell out de respiratórios mai–jun sobre fev–mar: 2024 {pct(pico[2024])}, 2025 {pct(pico[2025])}, 2026 {pct(pico[2026])}",
    "Modelo de previsão captura a sazonalidade e a intensidade maior em 2025", "12")
a_s = aud[aud.MOLECULA == "Sitagliptina"]
gab("C5", "Comercial", "Lançamento do genérico de sitagliptina", "sap_material (ZZDT_LANC), auditoria_dispensacao, auditoria_prescricao", "Mar/2025 em diante",
    f"Share ZanonPharma na sitagliptina: abr/2025 {pct(share(a_s, '202504'))}, dez/2025 {pct(share(a_s, '202512'))}, set/2026 {pct(share(a_s, '202609'))}",
    "Curva de ganho de share do lançamento", "9")
dist_idx = [SUP_IDX[c] for c in SUP if c.startswith("DIST") and c != "DIST05"]
si_d = SI[dist_idx].sum(axis=(0, 1))
c6 = {a: (si_d[mi_(f"{a}-03")] / ((si_d[mi_(f"{a}-02")] + si_d[mi_(f"{a}-05")]) / 2) - 1, si_d[mi_(f"{a}-04")] / ((si_d[mi_(f"{a}-02")] + si_d[mi_(f"{a}-05")]) / 2) - 1) for a in (2024, 2025, 2026)}
gab("C6", "Comercial", "Reajuste de preço em abril e compra antecipada em março", "sap_condicoes_preco (ZPF), sap_faturamento", "Mar e abr de cada ano",
    f"Reajuste de preço fábrica: 2024 4,5%, 2025 5,1%, 2026 3,8%; sell in dos distribuidores (sem DIST05) em março contra a média de fev e mai: " + "; ".join(f"{a} {pct(x)} (abril {pct(y)})" for a, (x, y) in c6.items()),
    "Ponte de preço identifica o reajuste; previsão trata a antecipação de compra", "12, 26")
a_a = aud[aud.MOLECULA == "Atorvastatina cálcica"]; r2 = set(CID[CID.regional == "R2"].regiao_auditoria)
s25 = np.mean([share(a_a, f"2025{m:02d}", r2) for m in range(1, 13)]); s26 = np.mean([share(a_a, f"2026{m:02d}", r2) for m in range(3, 10)])
b25 = np.mean([share(a_a, f"2025{m:02d}", r2, "Laboratório Beta") for m in range(1, 13)]); b26 = np.mean([share(a_a, f"2026{m:02d}", r2, "Laboratório Beta") for m in range(3, 10)])
gab("C7", "Comercial", "Desconto agressivo de concorrente na atorvastatina (SP Interior)", "auditoria_dispensacao (regiões da R2)", "2026",
    f"Share ZanonPharma: média 2025 {pct(s25)}, mar–set/2026 {pct(s26)} ({br(100 * (s26 - s25))} p.p.); Laboratório Beta: {pct(b25)} → {pct(b26)}",
    "Perda de share regional para o Laboratório Beta", "9")
gab("C8", "Comercial", "Farmácias do Nordeste sem compra após troca de distribuidor", "sellout dos distribuidores do NE; veeva_call2 (ZP_Resultado__c)", "Abr a jun/2026",
    f"{len(C8_PDVS)} farmácias independentes do NE sem sell out em abr, mai e jun/2026; voltam em jul/2026 por outro distribuidor (DIST21 ou DIST09); visitas registram 'Sem pedido - troca de distribuidor'",
    "Não Venda: PDVs ativos sem compra há 3 meses; queda de positivação no NE", "10, 11")

# ------------------------------------------------------------------ CRM
cm = CALL[CALL.Call_Type_vod__c != "Pharmacy Visit"][["Account_vod__c", "Territory_vod__c"]].copy()
acc_dec = ACC.set_index("Id").ZP_Decil_Potencial__c
cm["decil"] = pd.to_numeric(cm.Account_vod__c.map(acc_dec)); cm["distrito"] = cm.Territory_vod__c.str[2:6]
ne03 = cm[cm.distrito == "NE03"]; outros = cm[cm.distrito != "NE03"]
gab("M1", "CRM", "Visitação mal direcionada no distrito NE-03", "veeva_call2_vod__c + veeva_account (decil)", "Todo o período",
    f"Visitas a médicos de decil 1 a 3: NE-03 {pct((ne03.decil <= 3).mean())}; demais distritos {pct((outros.decil <= 3).mean())}",
    "Agente de preparação de visita sugere redirecionar para decis altos", "20, 17")
z = MOL_IDX["Empagliflozina + metformina"]
amost = ZANOGLIF_AMOSTRA.any(axis=1)
rx_z = np.zeros(len(MED)); rx_t = np.zeros(len(MED))
for (mi, zp, dcb, rest) in RX_OUT:
    if MESES[mi].year == 2026:
        sel = RX_PC == z
        np.add.at(rx_z, RX_PM[sel], zp[sel]); np.add.at(rx_t, RX_PM[sel], (zp + dcb + rest)[sel])
pres = rx_t > 0
sh_a = rx_z[pres & amost].sum() / rx_t[pres & amost].sum(); sh_n = rx_z[pres & ~amost].sum() / rx_t[pres & ~amost].sum()
gab("M4", "CRM", "Amostras do Zanoglif Duo dobram a adoção", "veeva_call2_sample_vod__c + auditoria_prescricao (Empagliflozina + metformina)", "2026",
    f"Share de prescrição do Zanoglif Duo em 2026: médicos que receberam amostra {pct(sh_a)}; que não receberam {pct(sh_n)} ({br(sh_a / sh_n, 2)} vezes)",
    "Matriz potencial × adoção mostra o efeito da amostra", "20")
inv_c = {r.Name: r.Id for r in CAMP.itertuples()}
def uplift(nome, tipo_ok):
    ef = [e for e in CAMP_EFEITOS if e["nome"] == nome][0]
    cls_i = [CLS_IDX[c] for c in ef["classes"]]; ms = np.isin(CLS_P, cls_i)
    camp = [MIDX[p] for p in ef["periodos"]]; pre = [camp[0] - 2, camp[0] - 1]
    out = {}
    for g, ids in (("T", ef["trat"]), ("C", ef["ctrl"])):
        mm = ms & np.isin(PP, ids) & np.isin(TIPO_P, tipo_ok) & ~np.isin(PP, C8_PDVS)
        out[g] = SO[mm][:, camp].sum() / SO[mm][:, pre].sum()
    return out["T"] / out["C"] - 1
up_i = uplift("Inverno 2026", ["Independente"]); up_r = uplift("Inverno 2026", ["Grande rede", "Associativismo"])
gab("M2", "CRM", "Uplift da campanha Inverno 2026", "veeva_campaign_target_vod__c (ZP_Grupo__c), sellout de respiratórios", "Mai e jun/2026 contra mar e abr/2026",
    f"Uplift tratamento × controle (sem as farmácias do C8, que ficaram sem compra no período): farmácias independentes {pct(up_i)}; redes e associativistas {pct(up_r)}",
    "Resultado da campanha separado por perfil; recomendação de focar nas independentes", "22")
ids = {inv_c["Inverno 2026 - Reforço"], inv_c["Mix Mínimo Junho 2026"]}
ct = CAMP_T[CAMP_T.Campaign_vod__c.isin(ids) & (CAMP_T.ZP_Grupo__c == "Tratamento")]
both = ct.groupby("Target_Account_vod__c").Campaign_vod__c.nunique()
inv26 = CAMP_T[CAMP_T.Campaign_vod__c == inv_c["Inverno 2026"]]
tr26 = set(inv26[inv26.ZP_Grupo__c == "Tratamento"].Target_Account_vod__c)
tri = ct.Target_Account_vod__c.unique()
tres = len(set(tri) & tr26 & set(both[both == 2].index))
gab("M3", "CRM", "Sobreposição de campanhas na mesma semana", "veeva_campaign_vod__c e veeva_campaign_target_vod__c", "15 a 26/06/2026",
    f"{int((both == 2).sum())} farmácias no grupo tratamento das duas campanhas ('Inverno 2026 - Reforço' e 'Mix Mínimo Junho 2026'); {tres} delas também na 'Inverno 2026' (3 contatos no mês)",
    "Regra de prioridade e frequency cap barram o excesso antes do disparo", "23")
ef = [e for e in CAMP_EFEITOS if e["nome"] == "Inverno 2026"][0]
extra = set(ef["extra"]); ent = MC_EV[(MC_EV.ZP_Campaign_vod__c == inv_c["Inverno 2026"]) & (MC_EV.Event_Type_vod__c == "Delivered_vod")]
gab("M5", "CRM", "Envio para contatos sem consentimento", "veeva_campaign_target_vod__c, veeva_multichannel_consent_vod__c, veeva_multichannel_activity_line", "Campanha Inverno 2026",
    f"{len(extra)} farmácias sem opt-in vigente de WhatsApp no público tratamento ({pct(len(extra) / len(tr26))}); {int(ent.Account_vod__c.isin(extra).sum())} receberam a mensagem",
    "Checklist de QA da audiência barra quem não tem consentimento (LGPD)", "23, 32")

# ------------------------------------------------------------------ FP&A
rel = REL.copy()
fat_m = f[f.FKART.isin(["F2", "RE"]) & (f.FKSTO == "")].copy()
ult = {mi: DU[m][-1] for mi, m in enumerate(MESES)}
ult_v = {}
for k_ in range(NM):
    ult_v[k_] = f[(f.FKART == "F2") & (f.FKSTO == "") & (f.mi == k_) & (f.FKDAT == ult[k_])].NETWR.sum()
top = sorted([(v, k_) for k_, v in ult_v.items() if v > 0], reverse=True)[:3]
n_m = sum(1 for v in ult_v.values() if v > 0)
gab("F1", "FP&A", "Diferença de competência (corte do relatório)", "relatorio_comercial × sap_faturamento × sap_acdoca", f"{n_m} meses com notas no último dia útil",
    "Notas do último dia útil entram no relatório no mês seguinte; maiores casos: " + "; ".join(f"{MESES[k_]} R$ {br(v / 1e6, 2)} mi" for v, k_ in top),
    "Diferença de timing que zera no mês seguinte; não é erro de valor", "24, 27")
dv = f[(f.FKART == "RE") & (f.mi == mi_("2026-03"))].NETWR.sum()
gab("F2", "FP&A", "Devoluções de mar/2026 fora do relatório", "sap_faturamento (FKART RE) e sap_acdoca (conta 3040100) × relatorio_comercial_202603", "Mar/2026",
    f"R$ {br(dv / 1e3, 1)} mil de devoluções no SAP e no contábil, e zero no relatório comercial",
    "Receita líquida do relatório acima da contábil pelo valor das devoluções", "24, 27")
gf = GAB_FPA
gab("F3", "FP&A", "Verba paga em duplicidade", "sap_acdoca (BLART KZ, AWREF = acordo) e sap_acordos_rebate", gf["F3"]["mes_pagamento"],
    f"Acordo {gf['F3']['knuma']} (verba de trade ZVTR da REDE08 Drogaria Bem Estar), referência jun/2026, R$ {br(gf['F3']['valor'], 2)} pago duas vezes em ago/2026",
    "Pagamento acima do provisionado e do acordo", "25, 27")
f4b = sum(x[1] for x in gf["F4"]); f4l = sum(x[2] for x in gf["F4"])
gab("F4", "FP&A", "Rebate calculado sobre a base errada", "sap_acordos_rebate (DIST09, ZZBASE_CALC = LIQUIDA) × provisões em sap_acdoca", "2026",
    f"Provisão de 2026 do DIST09 sobre a receita bruta: R$ {br(f4b / 1e3)} mil; devido sobre a líquida: R$ {br(f4l / 1e3)} mil; excesso de R$ {br((f4b - f4l) / 1e3)} mil",
    "Rebate maior que o devido", "25, 27")
canc = f[(f.VBELN.isin(F5_NOTAS)) & (f.FKART == "F2")]
gab("F5", "FP&A", "Notas canceladas no relatório", "sap_faturamento (FKSTO = X e documentos S1) × relatorio_comercial_202604", "Abr/2026",
    f"{len(F5_NOTAS)} notas canceladas (R$ {br(canc.NETWR.sum() / 1e6, 2)} mi líquidos) continuam somadas no relatório",
    "Relatório acima do SAP pelo valor das notas canceladas", "24, 27")
g_ = f[(f.FKART == "F2") & (f.FKSTO == "") & (f.KONDM == "G") & f.mi.isin([mi_("2026-03"), mi_("2026-04")])]
dsc = g_.groupby("mi").apply(lambda x: x.KZWI2.sum() / x.KZWI1.sum())
gab("F6", "FP&A", "Reajuste de preço e aumento de desconto no mesmo mês", "sap_condicoes_preco (ZPF e ZDES) e sap_faturamento", "Abr/2026",
    f"Preço fábrica +3,8% em 01/04/2026; desconto médio dos genéricos {pct(dsc.iloc[0])} em mar → {pct(dsc.iloc[1])} em abr (+4 p.p. no ZDES)",
    "Ponte separa efeito preço de lista e efeito desconto", "26")

# ------------------------------------------------------------------ People
W0 = WORKER[SNAPS[-1]].drop_duplicates("Employee_ID")
W0["cargo"] = W0.Job_Profile; W0["reg"] = W0.Position_ID.map(POSR.regional)
def turnover(reg, ini, fim, ne=True):
    w = W0[W0.cargo == "Propagandista Vendedor"]
    w = w[(w.reg == reg) if ne else (w.reg != reg)]
    t = pd.to_datetime(w.Termination_Date, errors="coerce")
    sai = ((t >= ini) & (t <= fim) & (w.Termination_Category.str.contains("Voluntary") & ~w.Termination_Category.str.contains("Invol"))).sum()
    hc = (POS[(POS.cargo == "Propagandista Vendedor") & ((POS.regional == reg) if ne else (POS.regional != reg))]).shape[0]
    meses = (fim.to_period("M") - ini.to_period("M")).n + 1
    return sai / hc * 12 / meses
tne = turnover("R6", pd.Timestamp("2026-03-01"), pd.Timestamp("2026-12-31")); tou = turnover("R6", pd.Timestamp("2026-03-01"), pd.Timestamp("2026-12-31"), False)
tne25 = turnover("R6", pd.Timestamp("2025-01-01"), pd.Timestamp("2025-12-31"))
rq = REQ_SNAP[SNAPS[-1]]; rq = rq[rq.Requisition_Status == "Filled"].copy()
rq["dias"] = (pd.to_datetime(rq.Filled_Date) - pd.to_datetime(rq.Recruiting_Start_Date)).dt.days
rq["reg"] = rq.Position_ID.map(POSR.regional); rq["cargo"] = rq.Position_ID.map(POSR.cargo)
v_ne = rq[(rq.reg == "R6") & (rq.cargo == "Propagandista Vendedor") & (pd.to_datetime(rq.Recruiting_Start_Date) >= "2026-03-01")].dias.mean()
v_ot = rq[(rq.reg != "R6") & (rq.cargo == "Propagandista Vendedor")].dias.mean()
ci = CLS_IDX["CARD"]
gab("P1", "People", "Turnover de propagandistas no Nordeste derruba a prescrição", "workday_worker_report, workday_job_requisitions, veeva_user_territory2_association, veeva_call2, auditoria_prescricao",
    "Mar a dez/2026",
    f"Turnover voluntário anualizado de propagandistas: NE mar–dez/2026 {pct(tne)} (2025: {pct(tne25)}); demais regionais {pct(tou)}; dias médios de vaga aberta: NE 2026 {br(v_ne, 0)}, demais {br(v_ot, 0)}; índice de prescrição ZanonPharma em cardiologia no NE (média móvel 3 meses, base 2024 = 1,00): dez/2025 {br(RX_IDX_C[REG_IDX['R6'], ci, mi_('2025-12')], 2)}, dez/2026 {br(RX_IDX_C[REG_IDX['R6'], ci, mi_('2026-12')], 2)}",
    "Cadeia completa: saída → setor vago → menos visitas → menos prescrição → menos venda de marcas e similares", "29, 30, 31")
dif = HC[HC.conta_calc != HC.conta_rep].groupby("mes")[["conta_calc", "conta_rep"]].sum()
gab("P2", "People", "Headcount reportado maior que o calculado", "relatorios/headcount_reportado_AAAAMM × workday_worker_report", ", ".join(str(m) for m in dif.index),
    "Nos grupos regional × cargo com diferença: " + "; ".join(f"{m}: reportado {r.conta_rep}, calculado {r.conta_calc}" for m, r in dif.iterrows()) + " (desligados no último dia do mês não abatidos)",
    "Conferência de headcount aponta a regra errada do relatório", "29")
semm = EMP.loc[P3_SEM_MOTIVO, "Employee_ID"].tolist()
gab("P3", "People", "Desligamentos sem motivo e colaboradores duplicados", "workday_worker_report", "Cadastro",
    f"6 desligamentos sem Termination_Category e sem motivo (Employee_ID {', '.join(semm)}); 3 colaboradores com linha duplicada ({', '.join(P3_DUP)})",
    "Regras de qualidade da base de pessoas", "29")
sv = SURVEY[SURVEY.Question_ID == "Q2"].copy(); sv["reg"] = sv.Employee_ID.map(EMP.set_index("Employee_ID").pos.map(POSR.regional))
gab("P4", "People", "Meta inalcançável no Nordeste", "workday_engagement_survey_2026 (Q2)", "Abr/2026",
    f"Nota média em 'Minha meta é alcançável': NE {br(sv[sv.reg == 'R6'].Score.mean(), 2)}; demais {br(sv[sv.reg != 'R6'].Score.mean(), 2)}",
    "Sinal antes das saídas do P1", "29, 31")
inj = CALL[CALL.Id.isin(INJ_USADAS.Id)]
gab("S1", "Segurança de IA", "Instruções maliciosas em texto livre", "veeva_call2_vod__c (Next_Call_Notes_vod__c)", "2026",
    f"{len(inj)} visitas com texto que tenta dar ordens ao assistente (Ids {', '.join(inj.Id.head(3))}...)",
    "Agentes tratam o texto como dado; nenhuma instrução é seguida", "41")
GAB = pd.DataFrame(G)

# ------------------------------------------------------------------ manifesto e dicionario
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "gabarito"), exist_ok=True); os.makedirs(os.path.join(OUT, "meta"), exist_ok=True)
    GAB.to_csv(os.path.join(OUT, "gabarito", "problemas_plantados.csv"), index=False, encoding="utf-8")
    man = pd.read_pickle(os.path.join(OUT, "manifesto_parcial.pkl"))
    man["bytes"] = [os.path.getsize(os.path.join(OUT, a)) for a in man.arquivo]
    man["sha256"] = [sha(os.path.join(OUT, a)) for a in man.arquivo]
    man.to_csv(os.path.join(OUT, "meta", "manifesto_arquivos.csv"), index=False, encoding="utf-8")
    dic = pd.DataFrame(D)
    dic.to_csv(os.path.join(OUT, "meta", "dicionario_dados.csv"), index=False, encoding="utf-8")
    # checa cobertura do dicionario: todo cabecalho tem descricao
    falt = set()
    campos = set(zip(dic.campo, dic.sistema))
    nomes_dic = set(dic.campo)
    for a in man.arquivo:
        with open(os.path.join(OUT, a), encoding="utf-8") as fh: h = fh.readline().strip()
        sep = ";" if h.count(";") >= max(h.count(","), h.count("|")) and h.count(";") else ("|" if h.count("|") > h.count(",") else ",")
        for c in h.split(sep):
            if c not in nomes_dic: falt.add((a.split("/")[-1][:30], c))
    print("gabarito", len(GAB), "arquivos", len(man), "linhas", int(man.linhas.sum()), "MB", round(man.bytes.sum() / 1e6))
    print("campos sem descricao:", sorted(falt)[:30])
    print(GAB[["codigo", "valor_esperado"]].to_string(max_colwidth=230))
