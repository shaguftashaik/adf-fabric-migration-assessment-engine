# ============================================================
#  INPUT  : ADF JSON export file
#  OUTPUT : 
#    1. Control table SQL (ready to run in Fabric Lakehouse)
#    2. Lakehouse folder structure script
#    3. Complexity report (HTML)
# ============================================================


import json
import os
from datetime import datetime


# ── CONFIGURATION (INPUT: ADF_JSON_FILE, OUTPUT: Destination)──────────────────────────────────────────
ADF_JSON_PATH = "C:/Users/shashaik/Desktop/adf-to-fabric/input/dummy_adf_export.json"
OUTPUT_DIR    = "C:/Users/shashaik/Desktop/adf-to-fabric/output"
# Destination folder: doesnot exist- create else move on
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ── SOURCE TYPE MAPPING: ADF → Fabric ──────────────────────
# ADF JSON uses technical internal names for source types.
# This dictionary is a translation table that maps every ADF internal name to a plain English label that goes into the control table and the complexity report. 
# When the script finds AzureSqlSource in the JSON it writes Azure SQL in the output.
SOURCE_TYPE_MAP = {
    "AzureSqlSource"          : "Azure SQL",
    "AzureSqlDatabase"        : "Azure SQL",
    "RestSource"              : "REST API",
    "RestService"             : "REST API",
    "BlobSource"              : "CSV / Blob",
    "AzureBlobStorage"        : "CSV / Blob",
    "SharePointOnlineListSource": "SharePoint",
    "SharePointOnlineList"    : "SharePoint",
    "AzureBlobFSLinkedService": "ADLS Gen2"
}


# ── LOAD TYPE INFERENCE ─────────────────────────────────────
# Looks at a pipeline and figures out whether it is an incremental load or a full load.
# case-1: has a parameter called watermark. If yes - incremental.
# case-2: no watermark, then reads the SQL query inside the Copy activity and looks for keywords like UpdatedAt, ModifiedDate, LastModified in the WHERE clause. If it finds any of these - incremental.
# case-3: if the two check finds nothing - full load.
def infer_load_type(pipeline):
    """
    If the pipeline has a watermark parameter or
    a WHERE clause referencing watermark → incremental.
    Otherwise → full load.
    """
    parameters = pipeline.get("properties", {}).get("parameters", {})
    if "watermark" in parameters:
        return "incremental"
    activities = pipeline.get("properties", {}).get("activities", [])
    for act in activities:
        query = act.get("typeProperties", {}).get("source", {}).get("sqlReaderQuery", "")
        if "watermark" in query.lower() or "modifieddate" in query.lower() \
           or "updatedat" in query.lower() or "lastmodified" in query.lower():
            return "incremental"
    return "full"


# ── WATERMARK COLUMN INFERENCE ──────────────────────────────
# If  the pipeline is incremental, 
# this function tries to find which column is being used as the watermark.
# Most common watermark column names used in enterprise systems: UpdatedAt, ModifiedDate, LastUpdated, CreatedDate, OrderDate, LastModified. 
# Reads the SQL query from the pipeline and checks if any of these appear in it.
# If found - returns that column name. That goes into the watermark_col column of the control table.
# If not - returns None. The control table row gets NULL for watermark column, and the complexity report flags it for the engineer to fill in manually.
def infer_watermark_col(pipeline):
    """
    Try to extract the watermark column name from the SQL query.
    Look for WHERE clauses referencing common timestamp columns.
    """
    common_watermarks = [
        "UpdatedAt", "ModifiedDate", "LastUpdated",
        "CreatedDate", "OrderDate", "LastModified"
    ]
    activities = pipeline.get("properties", {}).get("activities", [])
    for act in activities:
        query = act.get("typeProperties", {}).get("source", {}).get("sqlReaderQuery", "")
        for col in common_watermarks:
            if col.lower() in query.lower():
                return col
    return None


# ── SOURCE TYPE EXTRACTION ──────────────────────────────────
# This function finds what type of system the data is coming from.
# case-1: looks at the Copy activity source type directly
# case-2: if the source type is not directly readable, it looks up which linked service the pipeline is using and checks that linked service's type instead. 
def get_source_type(pipeline, linked_services):
    """
    Find the linked service used by this pipeline
    and map it to a human-readable Fabric source type.
    """
    activities = pipeline.get("properties", {}).get("activities", [])
    for act in activities:
        src = act.get("typeProperties", {}).get("source", {})
        src_type = src.get("type", "")
        if src_type in SOURCE_TYPE_MAP:
            return SOURCE_TYPE_MAP[src_type]
        ls_name = src.get("linkedServiceName", "")
        for ls in linked_services:
            if ls["name"] == ls_name:
                ls_type = ls.get("type", "")
                if ls_type in SOURCE_TYPE_MAP:
                    return SOURCE_TYPE_MAP[ls_type]
    return "Unknown"


# ── ACTIVITY TYPE CHECK ─────────────────────────────────────
# Just returns a list of all activity type names inside a pipeline. 
# This is used by the next function to check whether a pipeline contains a Data Flow activity or an SSIS activity.
def get_activity_types(pipeline):
    activities = pipeline.get("properties", {}).get("activities", [])
    return [a.get("type", "") for a in activities]



# ── COMPLEXITY ASSESSMENT ───────────────────────────────────
# It looks at everything the previous functions found and decides whether a pipeline gets GREEN, ORANGE, or RED status.
# RED examples
# pipeline contains an ExecuteDataFlow activity - visual transformation logic inside ADF itself - cannot be auto-migrated - need to rewrite
# pipeline contains an ExecuteSSISPackage activity - there is no Fabric equivalent - need to re write
# ORANGE/AMVER examples
# source type - not identified from the JSON — something unusual or unsupported. The engineer needs to investigate manually.
# SharePoint connections in Fabric require service principal authentication which needs additional manual configuration beyond a standard connection. Flagged for manual attention.
def assess_complexity(pipeline, source_type):
    """
    Returns: status, reason, action
    GREEN  = migrates automatically via control table
    AMBER  = needs manual review
    RED    = needs re-engineering
    """
    activity_types = get_activity_types(pipeline)

    if "ExecuteDataFlow" in activity_types:
        return (
            "RED",
            "ADF Data Flow detected — visual transformation logic cannot be auto-migrated",
            "Re-express transformation logic in a Fabric PySpark Notebook"
        )
    if "ExecuteSSISPackage" in activity_types:
        return (
            "RED",
            "SSIS package activity detected — no direct Fabric equivalent",
            "Re-engineer in Fabric Notebook or keep in ADF temporarily"
        )
    if source_type == "Unknown":
        return (
            "AMBER",
            "Source type could not be identified from JSON",
            "Manually identify source and add connection in Fabric"
        )
    if source_type == "SharePoint":
        return (
            "AMBER",
            "SharePoint connector requires additional auth configuration in Fabric",
            "Manually configure SharePoint connection in Fabric using service principal"
        )
    return (
        "GREEN",
        "Standard copy pipeline — migrates via control table pattern",
        "Add Fabric connection credentials and validate"
    )

# ── SCHEDULE EXTRACTION ─────────────────────────────────────
# Reads the trigger attached to the pipeline
# formats it - extracts frequency, interval, and start time from the trigger's recurrence definition
# goes into the control table as the schedule column and into the complexity report
def get_schedule(pipeline):
    trigger = pipeline.get("trigger", {})
    recurrence = trigger.get("recurrence", {})
    freq = recurrence.get("frequency", "Unknown")
    interval = recurrence.get("interval", 1)
    start = trigger.get("recurrence", {}).get("startTime", "")
    time_str = start[11:16] if len(start) > 15 else "00:00"
    return f"Every {interval} {freq}(s) at {time_str} UTC"

# ══════════════════════════════════════════════════════════════
#  MAIN SCRIPT
# ══════════════════════════════════════════════════════════════

print("=" * 60)
print("  OSI Digital — ADF to Fabric Accelerator Script")
print("=" * 60)

print(f"\n Reading ADF JSON from: {ADF_JSON_PATH}\n")
# Loads the entire ADF JSON as a Python dictionary
with open(ADF_JSON_PATH, "r") as f:
    adf = json.load(f)

# Factory name goes into the report header. 
# Linked services are passed to get_source_type for the lookup. 
# Pipelines is the list we iterate over.
factory_name    = adf.get("factory", {}).get("name", "unknown-factory")
linked_services = adf.get("linkedServices", [])
pipelines       = adf.get("pipelines", [])

print(f" Factory Name    : {factory_name}")
print(f" Linked Services : {len(linked_services)}")
print(f" Pipelines found : {len(pipelines)}")
print()

# ── PARSE EACH PIPELINE ─────────────────────────────────────
# For each pipeline it calls all five functions
# get source type, infer load type, infer watermark column, get schedule, assess complexity
# Collects all the results into a list called results
# One dictionary per pipeline with every field is populated.
results = []

for pl in pipelines:
    name        = pl.get("name", "unknown")
    description = pl.get("properties", {}).get("description", "")
    source_type = get_source_type(pl, linked_services)
    load_type   = infer_load_type(pl)
    watermark   = infer_watermark_col(pl) if load_type == "incremental" else None
    schedule    = get_schedule(pl)
    status, reason, action = assess_complexity(pl, source_type)

    # derive target table name from pipeline name
    target_table = "bronze_" + name.replace("PL_Ingest_", "").replace("PL_Transform_", "").replace("PL_", "").lower()

    results.append({
        "pipeline_name" : name,
        "description"   : description,
        "source_type"   : source_type,
        "target_table"  : target_table,
        "load_type"     : load_type,
        "watermark_col" : watermark,
        "schedule"      : schedule,
        "status"        : status,
        "reason"        : reason,
        "action"        : action
    })

# ── SUMMARY ─────────────────────────────────────────────────
# printing the summary of all the findings
green = [r for r in results if r["status"] == "GREEN"]
amber = [r for r in results if r["status"] == "AMBER"]
red   = [r for r in results if r["status"] == "RED"]

print(f" Assessment Summary:")
print(f"   GREEN (auto-migrate via control table) : {len(green)}")
print(f"   AMBER (needs manual review)            : {len(amber)}")
print(f"   RED   (needs re-engineering)           : {len(red)}")
print()

# ══════════════════════════════════════════════════════════════
#  OUTPUT 1 — CONTROL TABLE SQL
# ══════════════════════════════════════════════════════════════
# 1. CREATE TABLE statement defining the schema of pipeline_control_config (control table name)
# 2. INSERT statement with one row per pipeline
# The values come from the results dictionary - source name from the pipeline name, source type from get_source_type, target table derived from the pipeline name with bronze_ prefix added, watermark column from infer_watermark_col, load type from infer_load_type, schedule from get_schedule.
# REEN pipelines get is_active = true. AMBER and RED pipelines get is_active = false. 
# This means when the engineer runs the master pipeline, it will only process the pipelines that are confirmed safe.
sql_lines = []
sql_lines.append("-- ============================================================")
sql_lines.append("--  OSI Digital — Auto-Generated Control Table")
sql_lines.append(f"--  Source ADF Factory : {factory_name}")
sql_lines.append(f"--  Generated on       : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
sql_lines.append("--  Run this in Fabric Lakehouse SQL endpoint")
sql_lines.append("-- ============================================================")
sql_lines.append("")
sql_lines.append("CREATE TABLE IF NOT EXISTS pipeline_control_config (")
sql_lines.append("  source_name     STRING,")
sql_lines.append("  source_type     STRING,")
sql_lines.append("  target_table    STRING,")
sql_lines.append("  watermark_col   STRING,")
sql_lines.append("  load_type       STRING,")
sql_lines.append("  schedule        STRING,")
sql_lines.append("  last_watermark  TIMESTAMP,")
sql_lines.append("  is_active       BOOLEAN")
sql_lines.append(");")
sql_lines.append("")
sql_lines.append("-- Auto-populated rows from ADF JSON")
sql_lines.append("-- NOTE: Review AMBER and RED rows before activating")
sql_lines.append("")
sql_lines.append("INSERT INTO pipeline_control_config VALUES")

insert_rows = []
for r in results:
    wm     = f"'{r['watermark_col']}'" if r["watermark_col"] else "NULL"
    active = "true" if r["status"] == "GREEN" else "false"
    row = (
        f"  ('{r['pipeline_name']}', '{r['source_type']}', "
        f"'{r['target_table']}', {wm}, "
        f"'{r['load_type']}', '{r['schedule']}', NULL, {active})"
    )
    insert_rows.append(row)

sql_lines.append(",\n".join(insert_rows) + ";")

sql_output = "\n".join(sql_lines)
sql_path = os.path.join(OUTPUT_DIR, "01_control_table.sql")
with open(sql_path, "w", encoding="utf-8") as f:
    f.write(sql_output)
print(f" [1/3] Control table SQL generated → 01_control_table.sql")

# ══════════════════════════════════════════════════════════════
#  OUTPUT 2 — LAKEHOUSE FOLDER STRUCTURE
# ══════════════════════════════════════════════════════════════

bronze_tables = [r["target_table"] for r in results if r["status"] == "GREEN"]

folder_lines = []
folder_lines.append("# ============================================================")
folder_lines.append("#  OSI Digital — Lakehouse Folder Structure")
folder_lines.append(f"#  Generated from ADF Factory: {factory_name}")
folder_lines.append("# ============================================================")
folder_lines.append("#  Run this in a Fabric Notebook to create the folder structure")
folder_lines.append("")
folder_lines.append("# In a real Fabric environment this uses the Fabric REST API")
folder_lines.append("# or the notebookutils library to create Lakehouse directories")
folder_lines.append("")
folder_lines.append("lakehouse_structure = {")
folder_lines.append('    "Bronze": [')
for t in bronze_tables:
    folder_lines.append(f'        "{t}",')
folder_lines.append('    ],')
folder_lines.append('    "Silver": [')
for t in bronze_tables:
    silver = t.replace("bronze_", "silver_")
    folder_lines.append(f'        "{silver}",')
folder_lines.append('    ],')
folder_lines.append('    "Gold": [')
folder_lines.append('        "gold_sales_summary",')
folder_lines.append('        "gold_customer_360",')
folder_lines.append('        "gold_inventory_snapshot"')
folder_lines.append('    ]')
folder_lines.append("}")
folder_lines.append("")
folder_lines.append("# Print structure for review")
folder_lines.append("for layer, tables in lakehouse_structure.items():")
folder_lines.append('    print(f"\\n{layer} Layer")')
folder_lines.append('    print("-" * 30)')
folder_lines.append("    for table in tables:")
folder_lines.append('        print(f"  --> {table}")')

folder_output = "\n".join(folder_lines)
folder_path = os.path.join(OUTPUT_DIR, "02_lakehouse_structure.py")
with open(folder_path, "w", encoding="utf-8") as f:
    f.write(folder_output)
print(f" [2/3] Lakehouse structure script generated → 02_lakehouse_structure.py")

# ══════════════════════════════════════════════════════════════
#  OUTPUT 3 — COMPLEXITY REPORT (HTML)
# ══════════════════════════════════════════════════════════════
# based on all the above information collected above - it will generate a visual document giving insights
# they always reflect the actual JSON that was processed
# team can read this document with a client and go through every pipeline together
def status_badge(status):
    colors = {
        "GREEN": ("#d1fae5", "#065f46", "Auto-Migrate"),
        "AMBER": ("#fef3c7", "#92400e", "Needs Review"),
        "RED"  : ("#fee2e2", "#991b1b", "Re-Engineer")
    }
    bg, fg, label = colors.get(status, ("#f1f5f9", "#374151", status))
    return f'<span style="background:{bg};color:{fg};padding:3px 10px;border-radius:12px;font-size:11px;font-weight:700;">{label}</span>'

rows_html = ""
for i, r in enumerate(results):
    bg = "#f8fafc" if i % 2 == 0 else "#ffffff"
    wm = r["watermark_col"] if r["watermark_col"] else '<span style="color:#94a3b8">NULL</span>'
    rows_html += f"""
    <tr style="background:{bg};border-bottom:1px solid #e2e8f0;">
      <td style="padding:12px 14px;font-weight:600;color:#1e293b;font-size:12px;">{r['pipeline_name']}</td>
      <td style="padding:12px 14px;font-size:12px;color:#374151;">{r['source_type']}</td>
      <td style="padding:12px 14px;font-size:12px;color:#374151;">{r['target_table']}</td>
      <td style="padding:12px 14px;font-size:12px;color:#374151;">{wm}</td>
      <td style="padding:12px 14px;font-size:12px;color:#374151;">{r['load_type']}</td>
      <td style="padding:12px 14px;font-size:11px;color:#374151;">{r['schedule']}</td>
      <td style="padding:12px 14px;">{status_badge(r['status'])}</td>
      <td style="padding:12px 14px;font-size:11px;color:#64748b;">{r['action']}</td>
    </tr>"""

html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>OSI Digital — ADF to Fabric Migration Report</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:'Inter',sans-serif; background:#f1f5f9; padding:40px; }}
  .card {{ background:white; border-radius:12px; overflow:hidden; box-shadow:0 2px 12px rgba(0,0,0,0.08); margin-bottom:24px; }}
  .header {{ background:#0a1628; padding:24px 32px; }}
  .header h1 {{ color:white; font-size:20px; font-weight:700; }}
  .header p {{ color:#93c5fd; font-size:12px; margin-top:6px; }}
  .stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:16px; padding:24px 32px; background:#f8fafc; border-bottom:1px solid #e2e8f0; }}
  .stat {{ text-align:center; }}
  .stat .num {{ font-size:28px; font-weight:700; }}
  .stat .lbl {{ font-size:11px; color:#64748b; margin-top:4px; }}
  .green {{ color:#10b981; }}
  .amber {{ color:#f59e0b; }}
  .red   {{ color:#ef4444; }}
  .blue  {{ color:#0078d4; }}
  table {{ width:100%; border-collapse:collapse; }}
  thead th {{ background:#0f2044; color:#00b4d8; font-size:11px; font-weight:700; padding:12px 14px; text-align:left; white-space:nowrap; letter-spacing:0.5px; }}
  .section-title {{ padding:16px 24px; font-size:13px; font-weight:700; color:#0a1628; border-bottom:1px solid #e2e8f0; background:#f8fafc; }}
  .footer {{ text-align:center; padding:20px; font-size:11px; color:#94a3b8; }}
</style>
</head>
<body>

<div class="card">
  <div class="header">
    <h1>OSI Digital — ADF to Fabric Migration Accelerator</h1>
    <p>Complexity Report &nbsp;·&nbsp; Source Factory: {factory_name} &nbsp;·&nbsp; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} UTC</p>
  </div>

  <div class="stats">
    <div class="stat"><div class="num blue">{len(pipelines)}</div><div class="lbl">Total Pipelines</div></div>
    <div class="stat"><div class="num green">{len(green)}</div><div class="lbl">Auto-Migrate (GREEN)</div></div>
    <div class="stat"><div class="num amber">{len(amber)}</div><div class="lbl">Needs Review (AMBER)</div></div>
    <div class="stat"><div class="num red">{len(red)}</div><div class="lbl">Re-Engineer (RED)</div></div>
  </div>
</div>

<div class="card">
  <div class="section-title">Pipeline Assessment — Full Detail</div>
  <div style="overflow-x:auto;">
    <table>
      <thead>
        <tr>
          <th>Pipeline Name</th>
          <th>Source Type</th>
          <th>Target Table (Bronze)</th>
          <th>Watermark Col</th>
          <th>Load Type</th>
          <th>Schedule</th>
          <th>Status</th>
          <th>Action Required</th>
        </tr>
      </thead>
      <tbody>{rows_html}</tbody>
    </table>
  </div>
</div>

<div class="card" style="padding:24px 32px;">
  <p style="font-size:13px;font-weight:700;color:#0a1628;margin-bottom:12px;">What happens next</p>
  <p style="font-size:13px;color:#475569;line-height:1.7;">
    <strong style="color:#10b981;">GREEN pipelines ({len(green)})</strong> — Control table rows have been auto-generated and are ready to activate once Fabric connection credentials are added.<br><br>
    <strong style="color:#f59e0b;">AMBER pipelines ({len(amber)})</strong> — Control table rows have been generated but marked inactive. Review the action column, configure the connection manually in Fabric, then set is_active = true.<br><br>
    <strong style="color:#ef4444;">RED pipelines ({len(red)})</strong> — These require re-engineering. ADF Data Flows must be re-expressed as PySpark notebooks. SSIS packages must be re-architected. Effort estimate to be scoped separately per pipeline.
  </p>
</div>

<div class="footer">OSI Digital · Data &amp; Analytics Practice · ADF to Fabric Accelerator v1.0</div>

</body>
</html>"""

report_path = os.path.join(OUTPUT_DIR, "03_complexity_report.html")
with open(report_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f" [3/3] Complexity report generated → 03_complexity_report.html")

print()
print("=" * 60)
print("  All outputs generated successfully")
print(f"  Output folder: {OUTPUT_DIR}")
print("=" * 60)
print()
print("  What to do next:")
print("  1. Run 01_control_table.sql in Fabric Lakehouse SQL endpoint")
print("  2. Run 02_lakehouse_structure.py in a Fabric Notebook")
print("  3. Review 03_complexity_report.html with the client")
print("  4. Add Fabric connection credentials for each source")
print("  5. Activate AMBER rows after manual review")
print("  6. Scope RED pipelines separately")
print()