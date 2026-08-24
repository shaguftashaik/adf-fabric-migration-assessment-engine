# ADF to Fabric Assessment Tool

## Overview

ADF to Fabric Assessment Tool is a Python-based migration assessment utility designed to analyze Azure Data Factory (ADF) export JSON files and generate planning artifacts for Microsoft Fabric migrations.

The tool evaluates existing ADF pipelines, identifies source systems, determines load patterns, assesses migration complexity, and generates implementation-ready outputs to support migration planning and effort estimation.

---

## Features

### Pipeline Discovery

Automatically scans ADF export files and extracts:

- Factory information
- Pipelines
- Activities
- Linked Services
- Pipeline metadata

### Source System Analysis

Identifies and classifies source systems, including:

- Azure SQL
- REST APIs
- Azure Blob Storage
- ADLS Gen2
- SharePoint

### Load Pattern Detection

Determines whether pipelines are configured for:

- Full Load
- Incremental Load

Incremental loads are detected using:

- Watermark parameters
- Query pattern analysis
- Common timestamp columns

### Watermark Identification

Attempts to identify watermark columns used for incremental processing.

Supported patterns include:

- UpdatedAt
- ModifiedDate
- LastUpdated
- CreatedDate
- OrderDate
- LastModified

### Migration Complexity Assessment

Classifies pipelines into migration categories:

| Status | Description |
|----------|------------|
| GREEN | Ready for metadata-driven migration |
| AMBER | Requires manual review |
| RED | Requires redesign or re-engineering |

Example complexity indicators:

#### GREEN
- Standard copy activities
- Supported source systems
- Clearly identifiable load patterns

#### AMBER
- Unknown source types
- SharePoint integrations
- Incomplete metadata

#### RED
- ExecuteDataFlow activities
- ExecuteSSISPackage activities
- Logic requiring manual reimplementation

---

## Outputs

### 1. Control Table SQL

Generates a Fabric-ready SQL script:

```sql
01_control_table.sql
```

Contains:

- Source Name
- Source Type
- Target Table
- Watermark Column
- Load Type
- Schedule
- Active Status

This output can be used as the foundation for a metadata-driven ingestion framework in Microsoft Fabric.

---

### 2. Lakehouse Structure Generator

Generates a Python script:

```python
02_lakehouse_structure.py
```

Creates a recommended:

- Bronze Layer
- Silver Layer
- Gold Layer

structure based on discovered pipelines.

---

### 3. Migration Complexity Report

Generates an HTML report:

```html
03_complexity_report.html
```

The report provides:

- Pipeline inventory
- Complexity assessment
- Migration recommendations
- Auto-migration candidates
- Manual review requirements
- Re-engineering candidates

---

## Assessment Logic

### Source Type Mapping

ADF source definitions are translated into business-friendly source classifications.

### Load Type Inference

The tool analyzes:

- Pipeline parameters
- SQL queries
- Watermark references

to determine whether a pipeline is incremental or full load.

### Complexity Analysis

The assessment engine reviews:

- Activity types
- Source systems
- Migration compatibility
- Implementation effort

and assigns an overall migration status.

---

## Example Workflow

```text
ADF Export JSON
       │
       ▼
Assessment Tool
       │
       ├── Source Analysis
       ├── Load Pattern Detection
       ├── Watermark Discovery
       ├── Pipeline Assessment
       └── Complexity Classification
               │
               ▼
 ┌────────────────────────────┐
 │ Control Table SQL          │
 │ Lakehouse Structure Script │
 │ Assessment Report          │
 └────────────────────────────┘
```

---

## Project Structure

```text
project/
│
├── input/
│   └── adf_export.json
│
├── output/
│   ├── 01_control_table.sql
│   ├── 02_lakehouse_structure.py
│   └── 03_complexity_report.html
│
└── adf_to_fabric_assessment.py
```

---

## Usage

### Configure Input and Output Paths

```python
ADF_JSON_PATH = "path/to/adf_export.json"
OUTPUT_DIR = "path/to/output"
```

### Run

```bash
python adf_to_fabric_assessment.py
```

### Review Generated Artifacts

1. Execute the generated control table script in Fabric.
2. Review the lakehouse structure recommendations.
3. Analyze the migration complexity report.
4. Prioritize migration candidates based on assessment status.

---

## Use Cases

- ADF migration assessments
- Microsoft Fabric migration planning
- Data platform modernization initiatives
- Migration effort estimation
- Pipeline inventory analysis
- Metadata-driven architecture design

---

## Future Enhancements

- Fabric Pipeline generation
- Dataflow Gen2 recommendations
- Notebook generation
- Fabric API integration
- Migration sizing dashboard
- Cost estimation model
- Automated migration recommendations

---

## Technologies

- Python
- Azure Data Factory
- Microsoft Fabric
- SQL
- HTML Reporting

---

## Disclaimer

This tool performs metadata-based assessment and provides migration recommendations. Final migration decisions should be validated through detailed design and technical review.