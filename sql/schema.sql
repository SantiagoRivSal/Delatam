-- PostgreSQL schema used by server.py. SQL JSON payload keeps demo datasets portable.
CREATE SCHEMA IF NOT EXISTS delatam23_raw;
CREATE SCHEMA IF NOT EXISTS delatam23_core;
CREATE SCHEMA IF NOT EXISTS delatam23_reference;
CREATE SCHEMA IF NOT EXISTS delatam23_analytics;
CREATE SCHEMA IF NOT EXISTS delatam23_decisions;
CREATE SCHEMA IF NOT EXISTS delatam23_audit;
CREATE TABLE IF NOT EXISTS delatam23_raw.records(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_core.professionals(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_core.products(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_core.historical_projects(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_core.opportunities(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_reference.settings(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_analytics.analysis_snapshots(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_decisions.human_decisions(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_audit.etl_logs(id text PRIMARY KEY, payload text NOT NULL);
CREATE OR REPLACE VIEW delatam23_core.professional_capacity AS
SELECT id, payload::jsonb->>'role' AS role, payload::jsonb->>'office' AS office,
       (payload::jsonb->>'available')::numeric AS hours_now,
       (payload::jsonb->>'future')::numeric AS hours_future,
       (payload::jsonb->>'rate')::numeric AS rate
FROM delatam23_core.professionals;
CREATE OR REPLACE VIEW delatam23_core.opportunity_catalog AS
SELECT id,payload::jsonb->>'title' AS title,payload::jsonb->>'kind' AS kind,
       payload::jsonb->>'sector' AS sector,payload::jsonb->>'origin' AS origin,
       (payload::jsonb->>'amount')::numeric AS budget,payload::jsonb->>'url' AS source_url
FROM delatam23_core.opportunities;
CREATE TABLE IF NOT EXISTS delatam23_core.tender_documents(id text PRIMARY KEY, payload text NOT NULL);
CREATE TABLE IF NOT EXISTS delatam23_core.document_evidence(id text PRIMARY KEY, payload text NOT NULL);
