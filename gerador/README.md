# Gerador de dados da ZanonPharma

Gera todos os CSVs do projeto (dados, gabarito, dicionário e manifesto) com a seed 2026.
Duas execuções produzem arquivos idênticos (mesmo SHA-256 do `meta/manifesto_arquivos.csv`).

```
python gerar_dados.py <pasta_de_saida>
```

- Requisitos: Python 3.11 ou superior, `pandas` e `numpy`.
- Tempo: cerca de 6 minutos; saída de cerca de 1,2 GB.
- Etapas: `cache_p2.py` (cadastros, Workday e Veeva), `cache_p3.py` (prescrição, sell out, estoque e SAP),
  `p4_escrita.py` (contabilidade, BPC e gravação dos CSVs), `p5_controle.py` (gabarito, dicionário e manifesto).
