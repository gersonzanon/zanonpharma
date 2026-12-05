import pickle, p2c_atividades as P
import p1_base
nomes = ["EMP","OCUP","EVENTOS","REQS","POS","WORKER","JOBCHG","PERF","REQ_SNAP","SURVEY","SURVEY_Q","HC","TERR","UTA","USR",
         "ACC","ADDR","ATL","PCRM","CALL","SAMPLE","INJ_USADAS","CONS","CAMP","CAMP_T","MC_EV","CAMP_EFEITOS","M3_PDVS","MEV","MEV_ATT",
         "CALLS_MES","ZANOGLIF_AMOSTRA","C8_PDVS","P3_SEM_MOTIVO","P3_DUP","P_I5","MED_ID","PDV_SF","USR_ID","TERR_ID","MED","PDV"]
d = {n: getattr(P, n) for n in nomes}
d["_rng"] = p1_base.rng.bit_generator.state
import os
pickle.dump(d, open(os.environ.get("ZP_DEST2", "/home/claude/gen/p2.pkl"), "wb"), protocol=5)
print("ok")
