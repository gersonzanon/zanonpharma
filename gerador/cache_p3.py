import pickle, p3c_sap as P, p1_base
d = {}
for k, v in vars(P).items():
    if not k.isupper() or callable(v) or type(v).__name__ == "module": continue
    d[k] = v
d["_rng"] = p1_base.rng.bit_generator.state
import os
pickle.dump(d, open(os.environ.get("ZP_DEST3", "/home/claude/gen/p3.pkl"), "wb"), protocol=5)
print(len(d))
f2 = P.FATU[(P.FATU.FKART == "F2") & (P.FATU.FKSTO == "")]
print((f2.groupby(f2.FKDAT.dt.year).NETWR.sum() / 1e9).round(3).to_dict())
