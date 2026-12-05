-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Lab 01 · Bloco 1.10 — Limpeza dos objetos de teste
-- MAGIC Rodar só **depois** de concluir os testes de Genie, Lakeflow Designer, Power BI e dbt.
-- MAGIC Mantém o catálogo, os schemas e os volumes; apaga só o que foi criado para testar.

-- COMMAND ----------

DROP TABLE IF EXISTS zanonpharma.meta.teste_capacidade;
DROP TABLE IF EXISTS zanonpharma.meta.teste_designer;
DROP SCHEMA IF EXISTS zanonpharma.dbt_teste CASCADE;

-- COMMAND ----------

-- teste_vendas fica: é pequena (216 linhas) e serve de referência para o Genie e o Power BI até o Lab 13.
-- Os arquivos extraídos em /Volumes/zanonpharma/meta/testes/extracao podem ser apagados pelo Catalog Explorer.
SHOW TABLES IN zanonpharma.meta;
