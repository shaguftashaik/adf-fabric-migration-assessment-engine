# ============================================================
#  OSI Digital — Lakehouse Folder Structure
#  Generated from ADF Factory: client-adf-factory
# ============================================================
#  Run this in a Fabric Notebook to create the folder structure

# In a real Fabric environment this uses the Fabric REST API
# or the notebookutils library to create Lakehouse directories

lakehouse_structure = {
    "Bronze": [
        "bronze_crm_customers",
        "bronze_erp_orders",
        "bronze_erp_products",
        "bronze_salesforce_opportunities",
        "bronze_salesforce_accounts",
        "bronze_hr_employees",
        "bronze_hr_departments",
        "bronze_marketing_campaigns",
        "bronze_inventory_stock",
        "bronze_crm_supporttickets",
    ],
    "Silver": [
        "silver_crm_customers",
        "silver_erp_orders",
        "silver_erp_products",
        "silver_salesforce_opportunities",
        "silver_salesforce_accounts",
        "silver_hr_employees",
        "silver_hr_departments",
        "silver_marketing_campaigns",
        "silver_inventory_stock",
        "silver_crm_supporttickets",
    ],
    "Gold": [
        "gold_sales_summary",
        "gold_customer_360",
        "gold_inventory_snapshot"
    ]
}

# Print structure for review
for layer, tables in lakehouse_structure.items():
    print(f"\n{layer} Layer")
    print("-" * 30)
    for table in tables:
        print(f"  --> {table}")