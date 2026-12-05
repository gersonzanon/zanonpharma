# -*- coding: utf-8 -*-
"""ZanonPharma - gerador de dados sinteticos. Parte 1: parametros, utilitarios e cadastros."""
import numpy as np, pandas as pd, os, hashlib, string, unicodedata

SEED = 2026
rng = np.random.default_rng(SEED)

MESES = pd.period_range("2024-01", "2026-12", freq="M")
ULTIMO_INICIAL = pd.Period("2026-09", "M")
NM = len(MESES)
MIDX = {p: i for i, p in enumerate(MESES)}

def lote_de(p):
    return "carga_inicial" if p <= ULTIMO_INICIAL else f"lotes/{p.strftime('%Y-%m')}"

# ---------------------------------------------------------------- feriados e dias uteis
FERIADOS = pd.to_datetime([
    "2024-01-01", "2024-02-12", "2024-02-13", "2024-03-29", "2024-04-21", "2024-05-01", "2024-05-30", "2024-09-07",
    "2024-10-12", "2024-11-02", "2024-11-15", "2024-11-20", "2024-12-25",
    "2025-01-01", "2025-03-03", "2025-03-04", "2025-04-18", "2025-04-21", "2025-05-01", "2025-06-19", "2025-09-07",
    "2025-10-12", "2025-11-02", "2025-11-15", "2025-11-20", "2025-12-25",
    "2026-01-01", "2026-02-16", "2026-02-17", "2026-04-03", "2026-04-21", "2026-05-01", "2026-06-04", "2026-09-07",
    "2026-10-12", "2026-11-02", "2026-11-15", "2026-11-20", "2026-12-25"])

def dias_uteis(p):
    d = pd.date_range(p.start_time, p.end_time.normalize(), freq="B")
    return d[~d.isin(FERIADOS)]

DU = {p: dias_uteis(p) for p in MESES}

# ---------------------------------------------------------------- utilitarios
def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")

def dv_cnpj(base12):
    def dv(nums, pesos):
        s = sum(n * p for n, p in zip(nums, pesos)); r = s % 11
        return 0 if r < 2 else 11 - r
    n = [int(c) for c in base12]
    d1 = dv(n, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]); n.append(d1)
    d2 = dv(n, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])
    return f"{d1}{d2}"

def gera_cnpjs(k, usados):
    out = []
    while len(out) < k:
        raiz = f"{rng.integers(10_000_000, 99_999_999)}"
        base = raiz + "0001"
        if base in usados: continue
        usados.add(base); out.append(base + dv_cnpj(base))
    return out

def ean13(base12):
    s = sum((3 if i % 2 else 1) * int(c) for i, c in enumerate(base12))
    return base12 + str((10 - s % 10) % 10)

ALFA = string.digits + string.ascii_uppercase + string.ascii_lowercase
def sfid(prefixo, n):
    """Id no formato Salesforce de 18 caracteres (prefixo de 3 + 'ZP' + base62)."""
    out = []
    for i in n:
        s = ""; x = int(i)
        for _ in range(13):
            s = ALFA[x % 62] + s; x //= 62
        out.append(prefixo + "ZP" + s)
    return out

# ---------------------------------------------------------------- geografia
CIDADES = [
 # regional R1 - SP Capital e Grande SP
 ("São Paulo","SP","R1",12.0),("Guarulhos","SP","R1",1.4),("Osasco","SP","R1",.7),("Santo André","SP","R1",.7),
 ("São Bernardo do Campo","SP","R1",.8),("Mogi das Cruzes","SP","R1",.45),("Diadema","SP","R1",.4),("Carapicuíba","SP","R1",.4),
 ("Barueri","SP","R1",.3),("Taboão da Serra","SP","R1",.3),("Mauá","SP","R1",.45),("Suzano","SP","R1",.3),
 ("Itaquaquecetuba","SP","R1",.35),("Cotia","SP","R1",.27),
 # R2 - SP Interior e litoral
 ("Campinas","SP","R2",1.2),("Ribeirão Preto","SP","R2",.72),("Sorocaba","SP","R2",.7),("São José dos Campos","SP","R2",.73),
 ("Santos","SP","R2",.43),("Jundiaí","SP","R2",.44),("Piracicaba","SP","R2",.41),("Bauru","SP","R2",.38),
 ("São José do Rio Preto","SP","R2",.47),("Limeira","SP","R2",.3),("Franca","SP","R2",.36),("Indaiatuba","SP","R2",.26),
 ("Americana","SP","R2",.24),("Araraquara","SP","R2",.24),("Presidente Prudente","SP","R2",.23),("Marília","SP","R2",.24),
 ("São Carlos","SP","R2",.25),("Taubaté","SP","R2",.31),("Praia Grande","SP","R2",.33),("Sumaré","SP","R2",.29),
 # R3 - Sudeste
 ("Rio de Janeiro","RJ","R3",6.2),("São Gonçalo","RJ","R3",1.0),("Duque de Caxias","RJ","R3",.9),("Nova Iguaçu","RJ","R3",.8),
 ("Niterói","RJ","R3",.5),("Campos dos Goytacazes","RJ","R3",.5),("Petrópolis","RJ","R3",.3),("Volta Redonda","RJ","R3",.27),
 ("Belo Horizonte","MG","R3",2.3),("Contagem","MG","R3",.6),("Uberlândia","MG","R3",.7),("Juiz de Fora","MG","R3",.55),
 ("Betim","MG","R3",.45),("Montes Claros","MG","R3",.4),("Uberaba","MG","R3",.34),("Governador Valadares","MG","R3",.26),
 ("Ipatinga","MG","R3",.23),("Vitória","ES","R3",.32),("Vila Velha","ES","R3",.47),("Serra","ES","R3",.52),("Cariacica","ES","R3",.35),
 # R4 - Sul
 ("Curitiba","PR","R4",1.8),("Londrina","PR","R4",.57),("Maringá","PR","R4",.41),("Ponta Grossa","PR","R4",.36),
 ("Cascavel","PR","R4",.33),("São José dos Pinhais","PR","R4",.33),("Foz do Iguaçu","PR","R4",.26),("Joinville","SC","R4",.6),
 ("Florianópolis","SC","R4",.5),("Blumenau","SC","R4",.36),("São José","SC","R4",.25),("Chapecó","SC","R4",.23),
 ("Criciúma","SC","R4",.22),("Porto Alegre","RS","R4",1.33),("Caxias do Sul","RS","R4",.46),("Canoas","RS","R4",.35),
 ("Pelotas","RS","R4",.33),("Santa Maria","RS","R4",.27),("Gravataí","RS","R4",.27),("Novo Hamburgo","RS","R4",.23),("Passo Fundo","RS","R4",.2),
 # R5 - Centro-Oeste e Norte
 ("Brasília","DF","R5",2.8),("Goiânia","GO","R5",1.4),("Aparecida de Goiânia","GO","R5",.53),("Anápolis","GO","R5",.39),
 ("Cuiabá","MT","R5",.62),("Várzea Grande","MT","R5",.29),("Rondonópolis","MT","R5",.24),("Campo Grande","MS","R5",.9),
 ("Dourados","MS","R5",.24),("Palmas","TO","R5",.3),("Porto Velho","RO","R5",.46),("Rio Branco","AC","R5",.36),
 ("Manaus","AM","R5",2.1),("Boa Vista","RR","R5",.41),("Belém","PA","R5",1.3),("Ananindeua","PA","R5",.48),
 ("Santarém","PA","R5",.3),("Macapá","AP","R5",.44),
 # R6 - Nordeste
 ("Salvador","BA","R6",2.4),("Feira de Santana","BA","R6",.6),("Vitória da Conquista","BA","R6",.34),("Aracaju","SE","R6",.6),
 ("Maceió","AL","R6",.96),("Recife","PE","R6",1.5),("Jaboatão dos Guararapes","PE","R6",.64),("Olinda","PE","R6",.35),
 ("Caruaru","PE","R6",.36),("Petrolina","PE","R6",.35),("João Pessoa","PB","R6",.83),("Campina Grande","PB","R6",.41),
 ("Natal","RN","R6",.75),("Mossoró","RN","R6",.26),("Fortaleza","CE","R6",2.4),("Caucaia","CE","R6",.35),
 ("Juazeiro do Norte","CE","R6",.28),("Teresina","PI","R6",.87),("São Luís","MA","R6",1.0),("Imperatriz","MA","R6",.26),
]
CID = pd.DataFrame(CIDADES, columns=["cidade", "uf", "regional", "peso"])
CID["cid_id"] = np.arange(len(CID))
REGIONAIS = {"R1": ("SPC", "SP Capital e Grande SP"), "R2": ("SPI", "SP Interior"), "R3": ("SUD", "Sudeste"),
             "R4": ("SUL", "Sul"), "R5": ("CON", "Centro-Oeste e Norte"), "R6": ("NE", "Nordeste")}
N_DISTRITOS = {"R1": 5, "R2": 5, "R3": 6, "R4": 4, "R5": 4, "R6": 6}

def regiao_auditoria(row):
    if row.uf == "SP":
        if row.regional == "R1": return "SP-CAPITAL" if row.cidade == "São Paulo" else "SP-GRANDE SP"
        if row.cidade in ("Santos", "Praia Grande"): return "SP-LITORAL"
        if row.cidade in ("Campinas", "Jundiaí", "Piracicaba", "Limeira", "Indaiatuba", "Americana", "Sumaré"): return "SP-CAMPINAS"
        if row.cidade in ("São José dos Campos", "Taubaté", "Sorocaba"): return "SP-VALE E SOROCABA"
        return "SP-INTERIOR OESTE"
    if row.uf == "RJ": return "RJ-CAPITAL" if row.cidade == "Rio de Janeiro" else "RJ-INTERIOR E GRANDE RIO"
    if row.uf == "MG": return "MG-GRANDE BH" if row.cidade in ("Belo Horizonte", "Contagem", "Betim") else "MG-INTERIOR"
    if row.uf in ("AC", "RO", "RR", "AP", "TO"): return "NORTE-DEMAIS"
    return f"{row.uf}"
CID["regiao_auditoria"] = CID.apply(regiao_auditoria, axis=1)

# ---------------------------------------------------------------- produtos
# (molecula, classe, atc, apresentacoes [(conc, forma, qtd)], categorias, popularidade, pf_base, share_zp_base)
CLASSES = {
 "CARD": "Cardiovascular", "DIAB": "Diabetes e metabolismo", "SNC": "Sistema nervoso central",
 "ANTI": "Anti-infecciosos", "RESP": "Respiratório", "DOR": "Dor e analgesia", "GAST": "Gastrointestinal",
 "DERM": "Dermatologia", "MULH": "Saúde da mulher", "VITA": "Vitaminas e suplementos"}
MATKL = {"CARD": "ZP-CARD", "DIAB": "ZP-DIAB", "SNC": "ZP-SNC", "ANTI": "ZP-ANTI", "RESP": "ZP-RESP",
         "DOR": "ZP-DOR", "GAST": "ZP-GAST", "DERM": "ZP-DERM", "MULH": "ZP-MULH", "VITA": "ZP-VITA"}
MOLS = [
 ("Losartana potássica","CARD","C09",[("50 mg","comprimido",30),("100 mg","comprimido",30)],["G","S"],10.0,14.0,.22),
 ("Atorvastatina cálcica","CARD","C10",[("20 mg","comprimido",30),("40 mg","comprimido",30)],["G","M"],7.0,38.0,.24),
 ("Rosuvastatina cálcica","CARD","C10",[("10 mg","comprimido",30),("20 mg","comprimido",30)],["G","M"],5.0,52.0,.18),
 ("Anlodipino","CARD","C08",[("5 mg","comprimido",30),("10 mg","comprimido",30)],["G","S"],6.0,12.0,.2),
 ("Hidroclorotiazida","CARD","C03",[("25 mg","comprimido",30)],["G"],5.0,6.0,.15),
 ("Valsartana","CARD","C09",[("160 mg","comprimido",30),("320 mg","comprimido",30)],["G","M"],3.5,58.0,.2),
 ("Olmesartana medoxomila","CARD","C09",[("20 mg","comprimido",30),("40 mg","comprimido",30)],["G","M"],3.5,72.0,.21),
 ("Carvedilol","CARD","C07",[("6,25 mg","comprimido",30),("12,5 mg","comprimido",30)],["G"],3.0,18.0,.17),
 ("Clopidogrel","CARD","B01",[("75 mg","comprimido",28)],["G","M"],3.0,48.0,.19),
 ("Ácido acetilsalicílico","CARD","B01",[("100 mg","comprimido",30)],["P"],6.0,7.0,.12),
 ("Metformina","DIAB","A10",[("500 mg","comprimido",30),("850 mg","comprimido",30)],["G","S"],8.0,9.0,.2),
 ("Glibenclamida","DIAB","A10",[("5 mg","comprimido",30)],["G"],2.5,6.0,.15),
 ("Gliclazida","DIAB","A10",[("30 mg","comprimido MR",30),("60 mg","comprimido MR",30)],["G","M"],3.0,34.0,.18),
 ("Sitagliptina","DIAB","A10",[("50 mg","comprimido",28),("100 mg","comprimido",28)],["G"],3.0,62.0,.0),
 ("Empagliflozina + metformina","DIAB","A10",[("12,5/1000 mg","comprimido",60)],["M"],2.0,168.0,.0),
 ("Escitalopram","SNC","N06",[("10 mg","comprimido",30),("20 mg","comprimido",30)],["G","M"],5.0,46.0,.2),
 ("Sertralina","SNC","N06",[("50 mg","comprimido",30),("100 mg","comprimido",30)],["G","M"],5.0,40.0,.21),
 ("Clonazepam","SNC","N03",[("2 mg","comprimido",30),("2,5 mg/ml","solução oral",20)],["G","S"],4.0,12.0,.18),
 ("Quetiapina","SNC","N05",[("25 mg","comprimido",30),("100 mg","comprimido",30)],["G","M"],3.0,55.0,.17),
 ("Pregabalina","SNC","N03",[("75 mg","cápsula",30),("150 mg","cápsula",30)],["G","M"],3.5,64.0,.19),
 ("Amoxicilina","ANTI","J01",[("500 mg","cápsula",21),("250 mg/5 ml","suspensão",150)],["G","S"],6.0,18.0,.18),
 ("Azitromicina","ANTI","J01",[("500 mg","comprimido",3),("200 mg/5 ml","suspensão",15)],["G","S"],5.0,22.0,.2),
 ("Cefalexina","ANTI","J01",[("500 mg","cápsula",8)],["G"],3.0,16.0,.16),
 ("Ciprofloxacino","ANTI","J01",[("500 mg","comprimido",14)],["G"],2.5,20.0,.15),
 ("Amoxicilina + clavulanato","ANTI","J01",[("875/125 mg","comprimido",14)],["G","M"],3.0,58.0,.18),
 ("Acebrofilina","RESP","R05",[("50 mg/5 ml","xarope",120)],["G","S"],4.0,22.0,.2),
 ("Ambroxol","RESP","R05",[("30 mg/5 ml","xarope",120)],["P"],4.5,16.0,.16),
 ("Desloratadina","RESP","R06",[("5 mg","comprimido",10),("0,5 mg/ml","xarope",60)],["G","M"],4.0,28.0,.19),
 ("Paracetamol + fenilefrina + clorfeniramina","RESP","R05",[("400/4/4 mg","comprimido",20)],["P"],5.0,14.0,.15),
 ("Budesonida","RESP","R03",[("32 mcg","spray nasal",120)],["G","M"],2.5,48.0,.17),
 ("Dipirona","DOR","N02",[("500 mg","comprimido",10),("500 mg/ml","gotas",20)],["P"],9.0,8.0,.14),
 ("Paracetamol","DOR","N02",[("750 mg","comprimido",20),("200 mg/ml","gotas",15)],["P"],7.0,9.0,.13),
 ("Ibuprofeno","DOR","M01",[("400 mg","cápsula",10),("100 mg/ml","gotas",20)],["P"],6.0,12.0,.15),
 ("Nimesulida","DOR","M01",[("100 mg","comprimido",12)],["G","S"],5.0,10.0,.18),
 ("Ciclobenzaprina","DOR","M03",[("10 mg","comprimido",30)],["G","S"],3.5,20.0,.17),
 ("Omeprazol","GAST","A02",[("20 mg","cápsula",28),("40 mg","cápsula",14)],["G","S"],8.0,16.0,.2),
 ("Pantoprazol","GAST","A02",[("40 mg","comprimido",28)],["G","M"],5.0,36.0,.19),
 ("Domperidona","GAST","A03",[("10 mg","comprimido",30)],["G"],2.5,14.0,.16),
 ("Simeticona","GAST","A03",[("75 mg/ml","gotas",15)],["P"],4.0,9.0,.14),
 ("Ondansetrona","GAST","A04",[("8 mg","comprimido orodispersível",10)],["G","M"],2.5,32.0,.18),
 ("Cetoconazol","DERM","D01",[("20 mg/g","creme",30)],["G"],2.5,14.0,.16),
 ("Betametasona + gentamicina","DERM","D07",[("0,5/1 mg/g","creme",30)],["G","S"],3.0,18.0,.17),
 ("Isotretinoína","DERM","D10",[("20 mg","cápsula",30)],["G","M"],2.0,98.0,.18),
 ("Dexpantenol","DERM","D03",[("50 mg/g","pomada",30)],["P"],3.0,16.0,.15),
 ("Levonorgestrel + etinilestradiol","MULH","G03",[("0,15/0,03 mg","comprimido",21)],["G","M"],4.5,14.0,.19),
 ("Desogestrel","MULH","G03",[("75 mcg","comprimido",28)],["G","M"],3.5,24.0,.2),
 ("Drospirenona + etinilestradiol","MULH","G03",[("3/0,03 mg","comprimido",21)],["G","M"],3.5,36.0,.2),
 ("Colecalciferol","VITA","A11",[("7.000 UI","comprimido",4),("50.000 UI","cápsula",4)],["P","M"],5.0,24.0,.17),
 ("Ácido fólico + ferro","VITA","B03",[("400 mcg/40 mg","comprimido",30)],["P"],3.0,22.0,.15),
 ("Complexo B","VITA","A11",[("—","drágea",30)],["P"],3.0,12.0,.12),
 ("Enalapril","CARD","C09",[("10 mg","comprimido",30),("20 mg","comprimido",30)],["G"],4.0,9.0,.16),
 ("Sinvastatina","CARD","C10",[("20 mg","comprimido",30),("40 mg","comprimido",30)],["G"],4.5,12.0,.17),
 ("Espironolactona","CARD","C03",[("25 mg","comprimido",30)],["G"],2.5,14.0,.15),
 ("Furosemida","CARD","C03",[("40 mg","comprimido",20)],["G"],2.5,6.0,.14),
 ("Propranolol","CARD","C07",[("40 mg","comprimido",30)],["G"],2.5,6.0,.14),
 ("Glimepirida","DIAB","A10",[("2 mg","comprimido",30),("4 mg","comprimido",30)],["G","M"],3.0,28.0,.18),
 ("Fluoxetina","SNC","N06",[("20 mg","cápsula",30),("20 mg/ml","gotas",20)],["G","S"],4.0,14.0,.19),
 ("Amitriptilina","SNC","N06",[("25 mg","comprimido",30)],["G"],3.0,10.0,.16),
 ("Venlafaxina","SNC","N06",[("75 mg","cápsula LP",30),("150 mg","cápsula LP",30)],["G","M"],2.5,58.0,.18),
 ("Loratadina","RESP","R06",[("10 mg","comprimido",12),("1 mg/ml","xarope",100)],["P"],4.0,12.0,.15),
 ("Prednisolona","RESP","H02",[("3 mg/ml","solução oral",60),("20 mg","comprimido",10)],["G","S"],3.0,18.0,.17),
 ("Diclofenaco","DOR","M01",[("50 mg","comprimido",20),("10 mg/g","gel",60)],["G","P"],5.0,12.0,.16),
 ("Escopolamina","GAST","A03",[("10 mg","comprimido",20)],["P"],3.5,14.0,.15),
 ("Bromoprida","GAST","A03",[("10 mg","cápsula",20)],["G"],2.0,12.0,.15),
 ("Fluconazol","ANTI","J02",[("150 mg","cápsula",1)],["G","S"],3.0,10.0,.17),
 ("Metronidazol","ANTI","J01",[("400 mg","comprimido",20),("100 mg/g","gel vaginal",50)],["G"],2.5,14.0,.15),
 ("Ácido ascórbico","VITA","A11",[("1 g","comprimido efervescente",10)],["P"],3.0,16.0,.13),
]
MARCAS = {  # nomes comerciais inventados para similares (S) e marcas (M)
 ("Losartana potássica","S"):"Losartec", ("Atorvastatina cálcica","M"):"Lipizan", ("Rosuvastatina cálcica","M"):"Rosuvaz",
 ("Anlodipino","S"):"Pressolan", ("Valsartana","M"):"Valzartec", ("Olmesartana medoxomila","M"):"Olmezan",
 ("Clopidogrel","M"):"Plaquezan", ("Metformina","S"):"Glicomet ZP", ("Gliclazida","M"):"Glizan MR",
 ("Empagliflozina + metformina","M"):"Zanoglif Duo", ("Escitalopram","M"):"Escizan", ("Sertralina","M"):"Sertrazan",
 ("Clonazepam","S"):"Clonazan", ("Quetiapina","M"):"Quetizan", ("Pregabalina","M"):"Pregazan",
 ("Amoxicilina","S"):"Amoxizan", ("Azitromicina","S"):"Azitrozan", ("Amoxicilina + clavulanato","M"):"Clavuzan BD",
 ("Acebrofilina","S"):"Brônquizan", ("Desloratadina","M"):"Deslozan", ("Budesonida","M"):"Budezan Nasal",
 ("Nimesulida","S"):"Nimezan", ("Ciclobenzaprina","S"):"Miorrelax ZP", ("Omeprazol","S"):"Omezan",
 ("Pantoprazol","M"):"Pantozan", ("Ondansetrona","M"):"Ondazan ODT", ("Betametasona + gentamicina","S"):"Dermazan",
 ("Isotretinoína","M"):"Isotrezan", ("Levonorgestrel + etinilestradiol","M"):"Cyclezan", ("Desogestrel","M"):"Desozan",
 ("Drospirenona + etinilestradiol","M"):"Drospizan", ("Colecalciferol","M"):"Vitazan D",
 ("Ambroxol","P"):"Ambrozan Xarope", ("Paracetamol + fenilefrina + clorfeniramina","P"):"Gripzan",
 ("Dipirona","P"):"Dorzan", ("Paracetamol","P"):"Paracezan", ("Ibuprofeno","P"):"Ibuzan",
 ("Simeticona","P"):"Gaszan", ("Dexpantenol","P"):"Dexzan", ("Ácido fólico + ferro","P"):"Ferrozan Fólico",
 ("Colecalciferol","P"):"Vitazan D 7.000", ("Complexo B","P"):"Bezan", ("Ácido acetilsalicílico","P"):"Cardiozan AAS",
 ("Glimepirida","M"):"Glimezan", ("Fluoxetina","S"):"Fluozan", ("Venlafaxina","M"):"Venlazan XR", ("Loratadina","P"):"Lorazan",
 ("Prednisolona","S"):"Prednizan", ("Diclofenaco","P"):"Diclozan Gel", ("Escopolamina","P"):"Buscozan", ("Fluconazol","S"):"Flucozan",
 ("Ácido ascórbico","P"):"Vitazan C",
}
CAT_NOME = {"G": "Genérico", "S": "Similar", "P": "MIP", "M": "Marca"}
CAT_PRECO = {"G": 1.0, "S": 1.25, "P": 1.0, "M": 1.9}
LANC = {"Sitagliptina": pd.Period("2025-03", "M"), "Empagliflozina + metformina": pd.Period("2025-06", "M")}

def monta_produtos():
    rows = []; seq = 0
    for (mol, cl, atc, apres, cats, pop, pf, sh) in MOLS:
        for cat in cats:
            for (conc, forma, qtd) in apres:
                # MIP 'P' do colecalciferol so na 1a apresentacao; marca so na 2a
                if mol == "Colecalciferol" and ((cat == "P" and conc != "7.000 UI") or (cat == "M" and conc != "50.000 UI")):
                    continue
                if mol == "Diclofenaco" and ((cat == "P") != (forma == "gel")):
                    continue
                seq += 1
                nome_com = MARCAS.get((mol, cat), mol)
                if cat == "G": desc = f"{mol} {conc} {forma} c/{qtd} - genérico"
                else: desc = f"{nome_com} {conc} {forma} c/{qtd}"
                fator_conc = 1.0 + 0.35 * apres.index((conc, forma, qtd))
                rows.append(dict(seq=seq, molecula=mol, classe=cl, atc2=atc, concentracao=conc, forma=forma, qtd_emb=qtd,
                                 categoria=cat, nome_comercial=nome_com, descricao=desc,
                                 pop=pop * (1.0 if cat in "GP" else 0.55) / (1 + 0.6 * apres.index((conc, forma, qtd))),
                                 pf_2024=round(pf * CAT_PRECO[cat] * fator_conc * rng.uniform(.9, 1.1), 2),
                                 share_zp=sh))
    p = pd.DataFrame(rows)
    p["MATNR"] = [f"{10000000 + 10 * s}" for s in p.seq]
    p["EAN11"] = [ean13(f"789{1234}{s:05d}") for s in p.seq]
    p["MATKL"] = p.classe.map(MATKL)
    p["lancamento"] = p.molecula.map(LANC)
    p.loc[p.lancamento.isna(), "lancamento"] = pd.Period("2015-01", "M")
    return p

PROD = monta_produtos()
NP = len(PROD)

# reajuste anual de preco (abril) - preco fabrica (PF) e PMC
REAJ = {2024: 0.045, 2025: 0.051, 2026: 0.038}
def pf_mes(p):
    """PF vigente por SKU no mes p (vetor)."""
    f = 1.0
    if p >= pd.Period("2024-04", "M"): f *= 1 + REAJ[2024]
    if p >= pd.Period("2025-04", "M"): f *= 1 + REAJ[2025]
    if p >= pd.Period("2026-04", "M"): f *= 1 + REAJ[2026]
    return (PROD.pf_2024.values * f / (1 + REAJ[2024])).round(2)   # pf_2024 = preco de jan/2024

# ---------------------------------------------------------------- nomes
NOMES_M = ["João","Pedro","Lucas","Gabriel","Rafael","Bruno","Felipe","Gustavo","Thiago","André","Marcelo","Ricardo","Eduardo",
           "Fernando","Rodrigo","Daniel","Carlos","Paulo","Leonardo","Vinícius","Mateus","Diego","Fábio","Renato","Sérgio","Henrique",
           "Otávio","Caio","Murilo","Igor","Alexandre","Márcio","Roberto","Antônio","José","Luiz","Cláudio","Wagner","Júlio","Samuel"]
NOMES_F = ["Ana","Maria","Juliana","Fernanda","Camila","Patrícia","Aline","Beatriz","Larissa","Mariana","Carolina","Gabriela",
           "Renata","Vanessa","Luciana","Daniela","Letícia","Natália","Priscila","Tatiane","Cristina","Adriana","Simone","Bianca",
           "Isabela","Lívia","Débora","Raquel","Sabrina","Helena","Cláudia","Elaine","Rosana","Viviane","Mônica","Paula","Sônia","Lúcia"]
SOBREN = ["Silva","Santos","Oliveira","Souza","Rodrigues","Ferreira","Alves","Pereira","Lima","Gomes","Costa","Ribeiro","Martins",
          "Carvalho","Almeida","Lopes","Soares","Fernandes","Vieira","Barbosa","Rocha","Dias","Nascimento","Andrade","Moreira",
          "Nunes","Marques","Machado","Mendes","Freitas","Cardoso","Ramos","Gonçalves","Santana","Teixeira","Araújo","Pinto",
          "Campos","Moura","Cavalcanti","Monteiro","Correia","Batista","Farias","Peixoto","Duarte","Brito","Pires","Siqueira","Queiroz"]

def nomes(k, generos=None):
    g = generos if generos is not None else rng.choice(["M", "F"], k)
    pn = np.where(g == "M", rng.choice(NOMES_M, k), rng.choice(NOMES_F, k))
    s1 = rng.choice(SOBREN, k); s2 = rng.choice(SOBREN, k)
    return g, pn, np.array([f"{a} {b}" for a, b in zip(s1, s2)])

# ---------------------------------------------------------------- clientes diretos (SAP)
DIST = [  # codigo, nome, regional sede, nacional?
 ("DIST01","Distribuidora Horizonte Farma","R1",True),("DIST02","Pharmalog Distribuidora","R2",True),
 ("DIST03","Medsul Distribuição","R4",False),("DIST04","Rio Pharma Distribuidora","R3",False),
 ("DIST05","Centro-Norte Medicamentos","R5",False),("DIST06","Nordeste Saúde Distribuidora","R6",False),
 ("DIST07","Distrifarma Paulista","R2",False),("DIST08","Minas Med Distribuidora","R3",False),
 ("DIST09","Atlântico Distribuição Farmacêutica","R6",False),("DIST10","Planalto Farma","R5",False),
 ("DIST11","Grande SP Medicamentos","R1",False),("DIST12","Litoral Pharma Distribuidora","R2",False),
 ("DIST13","Serra Gaúcha Distribuidora","R4",False),("DIST14","Capixaba Medicamentos","R3",False),
 ("DIST15","Amazônia Farma","R5",False),("DIST16","Sertão Distribuidora de Medicamentos","R6",False),
 ("DIST17","Paraná Med","R4",False),("DIST18","Vale do Paraíba Farma","R2",False),("DIST19","Bahia Pharma","R6",False),
 ("DIST20","Pernambuco Distribuidora","R6",False),("DIST21","Ceará Med Distribuição","R6",False),
 ("DIST22","Santa Catarina Pharma","R4",False),("DIST23","Brasil Central Distribuidora","R5",True),
 ("DIST24","Carioca Distribuição","R3",False),("DIST25","Unifarma Nacional","R1",True)]
REDES = [  # codigo, nome, regional sede, nr de lojas, lojas fora da sede (%)
 ("REDE01","Drogarias Pague Bem","R1",420,.35),("REDE02","Rede Saúde Total","R2",300,.2),
 ("REDE03","Drogaria Rio Vida","R3",260,.1),("REDE04","Rede Pampa Farmácias","R4",360,.05),
 ("REDE05","Farmácias Sol Nascente","R6",280,.1),("REDE06","Drogarias Cerrado","R5",180,.1),
 ("REDE07","Rede Mais Saúde","R1",220,.3),("REDE08","Drogaria Bem Estar","R3",160,.15),
 ("REDE09","Farmácias Litoral Norte","R6",150,.1),("REDE10","Drogarias Popular Express","R2",140,.2),
 ("REDE11","Rede Vida Sul","R4",90,.1),("REDE12","Farmácias Amazônia","R5",70,.1)]
ASSOC = [(f"ASSOC{i:02d}", n, r) for i, (n, r) in enumerate([
 ("Associação Farmácias Unidas SP","R1"),("Rede Associativa Interior Paulista","R2"),("Farmácias Associadas do Rio","R3"),
 ("Associação Mineira de Farmácias","R3"),("Rede Farma Sul Associados","R4"),("Associação Gaúcha de Drogarias","R4"),
 ("Farmácias Associadas do Planalto","R5"),("Associação Farmácias do Norte","R5"),("Rede Associativa Nordeste","R6"),
 ("Associação Baiana de Farmácias","R6"),("Farmácias Unidas de Pernambuco","R6"),("Associação Cearense de Drogarias","R6"),
 ("Rede Associativa Capixaba","R3"),("Associação Paranaense de Farmácias","R4"),("Farmácias Associadas Paulistanas","R1")], 1)]
INST = [("INST01","Hospital Santa Clara (fictício)","R1"),("INST02","Rede Hospitalar Vida Plena","R2"),
        ("INST03","Hospital São Lucas do Sul","R4"),("INST04","Secretaria Estadual de Saúde - compras (fictícia)","R3"),
        ("INST05","Consórcio Intermunicipal de Saúde Centro-Oeste","R5"),("INST06","Hospital Nossa Senhora do Nordeste","R6"),
        ("INST07","Rede de Clínicas Bem Viver","R1"),("INST08","Hospital Universitário Fictício","R3")]

def monta_clientes():
    usados = set(); rows = []
    for c, n, r, nac in DIST: rows.append((c, n, r, "Distribuidor", "10", nac))
    for c, n, r, _, _ in REDES: rows.append((c, n, r, "Grande rede", "20", False))
    for c, n, r in ASSOC: rows.append((c, n, r, "Associativismo", "20", False))
    for c, n, r in INST: rows.append((c, n, r, "Institucional", "30", False))
    cl = pd.DataFrame(rows, columns=["codigo", "nome", "regional", "canal", "VTWEG", "nacional"])
    cl["KUNNR"] = [f"{1000000 + i:010d}" for i in range(1, len(cl) + 1)]
    cl["STCD1"] = gera_cnpjs(len(cl), usados)
    # cidade sede: maior cidade da regional (para redes e distribuidores, sorteio ponderado)
    cid_sede = []
    for r in cl.regional:
        c = CID[CID.regional == r]; cid_sede.append(rng.choice(c.cid_id.values, p=c.peso.values / c.peso.sum()))
    cl["cid_id"] = cid_sede
    cl["KDGRP"] = cl.canal.map({"Distribuidor": "01", "Grande rede": "02", "Associativismo": "03", "Institucional": "04"})
    return cl, usados

CLI, CNPJ_USADOS = monta_clientes()

# ---------------------------------------------------------------- estrutura comercial (distritos e setores)
def monta_estrutura():
    dist_rows = []
    for r, (ab, nome) in REGIONAIS.items():
        for i in range(1, N_DISTRITOS[r] + 1):
            dist_rows.append((r, f"{ab}-{i:02d}", f"Distrito {ab}-{i:02d}"))
    return pd.DataFrame(dist_rows, columns=["regional", "distrito", "nome_distrito"])

DISTRITOS = monta_estrutura()

def atribui_distrito(df):
    """Atribui distrito por blocos geograficos (cidade) dentro da regional."""
    df = df.copy(); df["distrito"] = ""
    for r in REGIONAIS:
        idx = df.index[df.regional == r]
        ordem = df.loc[idx].assign(_r=rng.random(len(idx))).sort_values(["cid_id", "_r"]).index
        ds = DISTRITOS[DISTRITOS.regional == r].distrito.values
        blocos = np.array_split(np.array(ordem), len(ds))
        for d, b in zip(ds, blocos): df.loc[b, "distrito"] = d
    return df

# ---------------------------------------------------------------- farmacias (PDV)
def monta_pdvs():
    rows = []
    def cidade_em(reg, k, conc_sede=None):
        c = CID[CID.regional == reg]
        return rng.choice(c.cid_id.values, size=k, p=c.peso.values / c.peso.sum())
    # lojas de rede
    for (cod, nome, reg, n, fora) in REDES:
        n_fora = int(n * fora)
        cids = list(cidade_em(reg, n - n_fora))
        if n_fora:
            outras = CID[CID.regional != reg]
            cids += list(rng.choice(outras.cid_id.values, size=n_fora, p=outras.peso.values / outras.peso.sum()))
        for c in cids: rows.append(dict(tipo="Grande rede", rede=cod, assoc="", cid_id=c))
    # associativistas
    for (cod, nome, reg) in ASSOC:
        for c in cidade_em(reg, 95): rows.append(dict(tipo="Associativismo", rede="", assoc=cod, cid_id=c))
    n_ind = 8000 - len(rows)
    tot = CID.peso / CID.peso.sum()
    for c in rng.choice(CID.cid_id.values, size=n_ind, p=tot.values):
        rows.append(dict(tipo="Independente", rede="", assoc="", cid_id=c))
    p = pd.DataFrame(rows)
    p = p.merge(CID[["cid_id", "cidade", "uf", "regional", "regiao_auditoria"]], on="cid_id", how="left")
    p["CNPJ"] = gera_cnpjs(len(p), CNPJ_USADOS)
    # cluster (porte): A maior
    probs = {"Grande rede": [.3, .45, .2, .05], "Associativismo": [.08, .3, .4, .22], "Independente": [.04, .18, .38, .40]}
    p["cluster"] = [rng.choice(list("ABCD"), p=probs[t]) for t in p.tipo]
    tam = {"A": 3.2, "B": 1.7, "C": 0.9, "D": 0.45}
    p["porte"] = p.cluster.map(tam) * rng.lognormal(0, .25, len(p))
    p = atribui_distrito(p)
    # fornecedor principal: rede propria ou distribuidor que atende a regional
    dist = CLI[CLI.canal == "Distribuidor"]
    forn = []
    for t, rede, reg in zip(p.tipo, p.rede, p.regional):
        if t == "Grande rede": forn.append(rede); continue
        cand = dist[(dist.regional == reg) | dist.nacional]
        w = np.where(cand.nacional, .5, 1.0)
        forn.append(rng.choice(cand.codigo.values, p=w / w.sum()))
    p["fornecedor"] = forn
    p["pdv_id"] = np.arange(len(p))
    pre = {"Grande rede": "", "Associativismo": "Farmácia", "Independente": "Drogaria"}
    pal = ["Central","Popular","Vida","Saúde","Bem Estar","São José","Santa Luzia","Nova","do Povo","Econômica","Familiar","Esperança",
           "Avenida","Primavera","Bom Jesus","Santa Rita","União","Progresso","Real","Brasil","Moderna","Viva Mais","Boa Saúde","Cristo Rei"]
    nomes_rede = {c: n for c, n, *_ in REDES}
    nm = []
    for i, (t, rede, cid) in enumerate(zip(p.tipo, p.rede, p.cidade)):
        if t == "Grande rede": nm.append(f"{nomes_rede[rede]} - Loja {i % 997 + 1}")
        else: nm.append(f"{pre[t]} {rng.choice(pal)} {cid.split()[0]}")
    p["nome"] = nm
    return p

PDV = monta_pdvs()

# ---------------------------------------------------------------- medicos
ESPEC = {  # especialidade: (peso, classes que prescreve com peso)
 "Clínica Médica": (.24, {"CARD": .3, "DIAB": .2, "GAST": .12, "DOR": .12, "ANTI": .1, "RESP": .08, "SNC": .08}),
 "Cardiologia": (.12, {"CARD": .85, "DIAB": .15}),
 "Endocrinologia": (.07, {"DIAB": .75, "CARD": .15, "VITA": .1}),
 "Pediatria": (.13, {"ANTI": .4, "RESP": .4, "DOR": .1, "VITA": .1}),
 "Ginecologia e Obstetrícia": (.12, {"MULH": .65, "VITA": .2, "ANTI": .15}),
 "Psiquiatria": (.08, {"SNC": 1.0}),
 "Ortopedia": (.12, {"DOR": .8, "VITA": .2}),
 "Dermatologia": (.12, {"DERM": .85, "ANTI": .15}),
}

def monta_medicos(n=15000):
    esp = rng.choice(list(ESPEC), size=n, p=[v[0] for v in ESPEC.values()])
    cid = rng.choice(CID.cid_id.values, size=n, p=(CID.peso / CID.peso.sum()).values)
    g, pn, sn = nomes(n)
    m = pd.DataFrame(dict(med_id=np.arange(n), especialidade=esp, cid_id=cid, genero=g, primeiro_nome=pn, sobrenome=sn))
    m = m.merge(CID[["cid_id", "cidade", "uf", "regional", "regiao_auditoria"]], on="cid_id", how="left")
    # CRM unico por UF
    m["crm"] = 0
    for uf, idx in m.groupby("uf").groups.items():
        m.loc[idx, "crm"] = rng.choice(np.arange(10000, 260000), size=len(idx), replace=False)
    m["decil"] = rng.choice(np.arange(1, 11), size=n)
    m["potencial"] = np.exp(0.28 * m.decil) * rng.lognormal(0, .2, n)
    m = atribui_distrito(m.set_index("med_id", drop=False)).reset_index(drop=True)
    return m

MED = monta_medicos()

# setores: 10 de visitacao por distrito; trade proporcional as farmacias (total 80)
def monta_setores():
    rows = []
    cont = PDV.groupby("distrito").size()
    quota = (cont / cont.sum() * 80)
    n_tr = np.floor(quota).astype(int)
    resto = 80 - n_tr.sum()
    for d in (quota - n_tr).sort_values(ascending=False).index[:resto]: n_tr[d] += 1
    for _, d in DISTRITOS.iterrows():
        dd = d.distrito.replace("-", "")
        for i in range(1, 11): rows.append((d.regional, d.distrito, f"V-{dd}-{i:02d}", "Visitação médica"))
        for i in range(1, n_tr[d.distrito] + 1): rows.append((d.regional, d.distrito, f"T-{dd}-{i:02d}", "Trade"))
    return pd.DataFrame(rows, columns=["regional", "distrito", "setor", "tipo_setor"])

SETORES = monta_setores()

def atribui_setor(df, tipo):
    df = df.copy(); df["setor"] = ""
    for d, idx in df.groupby("distrito").groups.items():
        sts = SETORES[(SETORES.distrito == d) & (SETORES.tipo_setor == tipo)].setor.values
        ordem = df.loc[idx].assign(_r=rng.random(len(idx))).sort_values(["cid_id", "_r"]).index
        for s, b in zip(sts, np.array_split(np.array(ordem), len(sts))): df.loc[b, "setor"] = s
    return df

MED = atribui_setor(MED, "Visitação médica")
PDV = atribui_setor(PDV, "Trade")

if __name__ == "__main__":
    print(len(PROD), PROD.categoria.value_counts().to_dict())
    print(len(CLI), CLI.canal.value_counts().to_dict())
    print(len(PDV), PDV.tipo.value_counts().to_dict(), PDV.cluster.value_counts().to_dict())
    print(len(MED), MED.especialidade.value_counts().head(3).to_dict())
    print(SETORES.tipo_setor.value_counts().to_dict(), len(DISTRITOS))
    print(PROD[["MATNR","EAN11","descricao","pf_2024"]].head(5).to_string())
