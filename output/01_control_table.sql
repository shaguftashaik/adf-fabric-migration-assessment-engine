-- ============================================================
--  OSI Digital — Auto-Generated Control Table
--  Source ADF Factory : client-adf-factory
--  Generated on       : 2026-06-29 15:00:02
--  Run this in Fabric Lakehouse SQL endpoint
-- ============================================================

CREATE TABLE IF NOT EXISTS pipeline_control_config (
  source_name     STRING,
  source_type     STRING,
  target_table    STRING,
  watermark_col   STRING,
  load_type       STRING,
  schedule        STRING,
  last_watermark  TIMESTAMP,
  is_active       BOOLEAN
);

-- Auto-populated rows from ADF JSON
-- NOTE: Review AMBER and RED rows before activating

INSERT INTO pipeline_control_config VALUES
  ('PL_Ingest_CRM_Customers', 'Azure SQL', 'bronze_crm_customers', 'UpdatedAt', 'incremental', 'Every 1 Day(s) at 02:00 UTC', NULL, true),
  ('PL_Ingest_ERP_Orders', 'Azure SQL', 'bronze_erp_orders', 'OrderDate', 'incremental', 'Every 1 Day(s) at 02:30 UTC', NULL, true),
  ('PL_Ingest_ERP_Products', 'Azure SQL', 'bronze_erp_products', 'ModifiedDate', 'incremental', 'Every 1 Day(s) at 03:00 UTC', NULL, true),
  ('PL_Ingest_Salesforce_Opportunities', 'REST API', 'bronze_salesforce_opportunities', NULL, 'incremental', 'Every 1 Day(s) at 02:15 UTC', NULL, true),
  ('PL_Ingest_Salesforce_Accounts', 'REST API', 'bronze_salesforce_accounts', NULL, 'full', 'Every 1 Week(s) at 01:00 UTC', NULL, true),
  ('PL_Ingest_HR_Employees', 'CSV / Blob', 'bronze_hr_employees', NULL, 'full', 'Every 1 Week(s) at 01:30 UTC', NULL, true),
  ('PL_Ingest_HR_Departments', 'CSV / Blob', 'bronze_hr_departments', NULL, 'full', 'Every 1 Week(s) at 01:45 UTC', NULL, true),
  ('PL_Ingest_Finance_Budget', 'SharePoint', 'bronze_finance_budget', NULL, 'full', 'Every 1 Month(s) at 00:00 UTC', NULL, false),
  ('PL_Ingest_Marketing_Campaigns', 'REST API', 'bronze_marketing_campaigns', NULL, 'incremental', 'Every 1 Day(s) at 03:30 UTC', NULL, true),
  ('PL_Ingest_Inventory_Stock', 'Azure SQL', 'bronze_inventory_stock', 'LastUpdated', 'incremental', 'Every 1 Day(s) at 04:00 UTC', NULL, true),
  ('PL_Transform_Sales_DataFlow', 'Unknown', 'bronze_sales_dataflow', NULL, 'full', 'Every 1 Day(s) at 05:00 UTC', NULL, false),
  ('PL_Ingest_CRM_SupportTickets', 'Azure SQL', 'bronze_crm_supporttickets', 'CreatedDate', 'incremental', 'Every 1 Day(s) at 02:45 UTC', NULL, true);