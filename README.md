# ZanonPharma — Inteligência Comercial, CRM, FP&A e People com Agentes de IA

> Projeto de portfólio com dados 100% sintéticos. A **ZanonPharma S.A.** é uma farmacêutica fictícia.

## O problema
Numa farmacêutica, comercial, marketing, trade, controladoria e RH olham números diferentes para a mesma venda. Arquivos de distribuidores chegam atrasados ou com layout trocado, a meta é discutida com números que não batem e a explicação do mês chega tarde à diretoria.

## A solução
Uma base única e certificada no **Databricks Free** (medalhão no Unity Catalog), com um dicionário de métricas, servindo cinco frentes:

- **Comercial:** Sell In vs Meta, sell out e estoque no canal, market share e prescrição, Mix Mínimo e ruptura, Top 5, Visita ao PDV, Não Venda e previsão de demanda.
- **Agentes comerciais:** monitor da ingestão, analista de meta, preparação de visita e assistente da força de campo.
- **CRM:** Customer 360 de farmácias e médicos, RFM, funil, audiências self-service no Lakeflow Designer e campanhas com grupo de controle.
- **FP&A:** fechamento comercial, reconciliação, verbas e rebates, ponte de variação e comentário executivo com IA.
- **People:** headcount, turnover e desempenho da força de campo, com o efeito dos territórios vagos nas vendas.

**Mensagem central:** o número vem da regra certificada; a IA investiga, explica e escreve.

## Arquitetura
Databricks Free Edition (Volumes, Auto Loader, Lakeflow, SQL Warehouse, Lakeflow Designer, Genie, Jobs, MLflow e modelos de IA servidos pelo Databricks) + Power BI. Os agentes só acessam dados por ferramentas (funções SQL do schema `agents`), com validação de número fiel, aprovação humana e trilha de auditoria.

## Etapas
| Etapa | Tema | Labs |
| --- | --- | --- |
| 0 | Fundação (inclui o Lab 5A: Git, Pull Requests e CI/CD) | 1 a 6 |
| 1 | Comercial | 7 a 13 |
| 2 | Agentes comerciais | 14 a 18 |
| 3 | CRM de farmácias e médicos | 19 a 23 |
| 4 | FP&A | 24 a 28 |
| 5 | People da força de campo | 29 a 31 |
| 6 | Operação e governança | 32 a 35 |
| 7 | IA avançada | 36 a 43 |
| 8 | Entrega | 44 |

Detalhes em `Projeto_ZanonPharma.md`.

## Dados
Dados 100% sintéticos no layout dos sistemas de origem: SAP S/4HANA e SAP BPC, Workday, Veeva CRM, 37 distribuidores e redes (5 layouts) e auditorias de dispensação e prescrição. São 3.322 CSVs, com 14,3 milhões de linhas, de jan/2024 a dez/2026, e 31 problemas e histórias plantados com gabarito. Os CSVs não estão no repositório: gere com `python gerador/gerar_dados.py <pasta>`. Os 29 zips usados na carga da landing (Lab 2) também ficam fora, e o gerador não os empacota.

## Status
Dados gerados em 26/11/2026. Labs concluídos: 1 (26/11/2026), 2 (30/11/2026), 3 (01/12/2026), 4 (01/12/2026) e 5 (02/12/2026). Próximo passo: Lab 5A (Git, Pull Requests e CI/CD) e, depois, Lab 6 (gold e dicionários).

## Como este repositório é versionado

Mudanças são feitas em uma branch, revisadas em Pull Request e só então vão para a `main`.