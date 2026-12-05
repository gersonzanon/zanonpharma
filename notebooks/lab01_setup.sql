-- Databricks notebook source
-- MAGIC %md
-- MAGIC # Lab 01 · Bloco 1.1 — Estrutura do Unity Catalog (ZanonPharma)
-- MAGIC Cria o catálogo do projeto, os schemas e os volumes usados em todos os labs.
-- MAGIC ```
-- MAGIC zanonpharma (catálogo)
-- MAGIC ├── landing  → volumes "zips" (zips recebidos) e "arquivos" (CSVs extraídos, como chegam)
-- MAGIC ├── bronze   → uma tabela Delta por fonte, sem regra de negócio
-- MAGIC ├── silver   → nomes de negócio, tipos, de-para, SCD2 e marcação de qualidade
-- MAGIC ├── gold     → modelo dimensional e regras certificadas
-- MAGIC ├── crm      → Customer 360, segmentos, audiências e campanhas (LGPD)
-- MAGIC ├── people   → base de pessoas da força de campo (acesso restrito)
-- MAGIC ├── meta     → dicionários, manifesto, parâmetros, dq_resultado e testes
-- MAGIC └── agents   → funções dos agentes, resultados, agent_log, aprovações e avaliações
-- MAGIC ```
-- MAGIC Linguagem: SQL · Compute: Serverless

-- COMMAND ----------

CREATE CATALOG IF NOT EXISTS zanonpharma
COMMENT 'Projeto ZanonPharma - farmacêutica fictícia; dados 100% sintéticos';

-- COMMAND ----------

USE CATALOG zanonpharma;

CREATE SCHEMA IF NOT EXISTS landing COMMENT 'Arquivos como chegam dos sistemas de origem (zips e CSVs)';
CREATE SCHEMA IF NOT EXISTS bronze  COMMENT 'Uma tabela Delta por fonte, sem transformação de regra';
CREATE SCHEMA IF NOT EXISTS silver  COMMENT 'Nomes de negócio, tipos padronizados, de-para, SCD2 e marcação de qualidade';
CREATE SCHEMA IF NOT EXISTS gold    COMMENT 'Modelo dimensional e tabelas de regras certificadas';
CREATE SCHEMA IF NOT EXISTS crm     COMMENT 'Customer 360, segmentos, audiências e campanhas (dados pessoais - LGPD)';
CREATE SCHEMA IF NOT EXISTS people  COMMENT 'Base de pessoas da força de campo (acesso restrito)';
CREATE SCHEMA IF NOT EXISTS meta    COMMENT 'Dicionários, manifesto, parâmetros, dq_resultado e testes de viabilidade';
CREATE SCHEMA IF NOT EXISTS agents  COMMENT 'Ferramentas e trilha dos agentes de IA';

CREATE VOLUME IF NOT EXISTS zanonpharma.landing.zips     COMMENT 'Zips recebidos (29 partes) e manifesto';
CREATE VOLUME IF NOT EXISTS zanonpharma.landing.arquivos COMMENT 'CSVs extraídos: carga_inicial/ e lotes/AAAA-MM/, uma pasta por sistema';
CREATE VOLUME IF NOT EXISTS zanonpharma.meta.testes      COMMENT 'Área temporária dos testes de viabilidade do Lab 1';

-- COMMAND ----------

-- Checkpoint 1: agents, bronze, crm, default, gold, information_schema, landing, meta, people, silver (10 linhas)
SHOW SCHEMAS IN zanonpharma;

-- COMMAND ----------

-- Checkpoint 2: arquivos, zips (2 linhas)
SHOW VOLUMES IN zanonpharma.landing;
