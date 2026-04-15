# Medical Equipment Mandatory Inspection Compliance Checker

Automatically compares the national mandatory inspection catalog for medical equipment against actual calibration records, detects uninspected/expired equipment, and outputs a remediation checklist organized by equipment category to assist the equipment department in proactively addressing issues before inspections.

## Core Features

- **Mandatory Inspection Catalog Data Model**: Supports loading mandatory inspection catalog in JSON format, including equipment categories, inspection intervals, and exemption conditions
- **Multi-format Calibration Record Loading**: Supports importing actual calibration records in CSV/JSON/Excel format
- **Compliance Checking Engine**: Detects violations such as uninspected/overdue inspections, in-use non-compliant equipment, and non-compliant exemption conditions
- **HTML Checklist Report**: Generates styled HTML reports with violation summaries and details organized by equipment category
- **CSV Export**: Exports violation details for further Excel analysis
- **CLI Interactive Tool**: Supports batch command-line processing and interactive input

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Prepare Data

1. Prepare a mandatory inspection catalog JSON file (see `data/national_inspection_dir_sample.json`)
2. Prepare calibration record files (CSV/JSON/Excel format, see `data/calibration_records_sample.csv`)

### Run Inspection

```bash
# Command line mode
python -m src.main check --inspection-dir data/national_inspection_dir_sample.json --calibration-file data/calibration_records_sample.csv --output-dir output

# Interactive mode
python -m src.main
```

### Output Reports

- HTML report: `output/compliance_report_YYYYMMDD.html`
- CSV details: `output/violations_YYYYMMDD.csv`

## Project Structure

```
equipment-compliance-checker/
├── .gitignore
├── README.md
├── requirements.txt
├── buymeacoffee.png
├── data/
│   ├── national_inspection_dir_sample.json
│   └── calibration_records_sample.csv
├── templates/
│   └── report_template.html
└── src/
    ├── __init__.py
    ├── config.py
    ├── models.py
    ├── cli.py
    ├── main.py
    ├── loaders/
    │   ├── __init__.py
    │   ├── directory_loader.py
    │   └── calibration_loader.py
    ├── engine/
    │   ├── __init__.py
    │   ├── rules.py
    │   └── compliance_engine.py
    └── reports/
        ├── __init__.py
        ├── html_generator.py
        └── csv_exporter.py
```

## Detection Rules

| Rule | Description | Priority |
|------|-------------|----------|
| Uninspected/Overdue | Last calibration date + inspection interval < current date | High |
| Non-compliant In-use | Equipment marked as "non-compliant" or "scrapped" but still in use | High |
| Non-compliant Exemption | Exemption expired but equipment still marked as exempt | Medium |
| Not in Catalog | Equipment category not found in mandatory inspection catalog | Low |

## Use Cases

- Annual mandatory inspection self-check by equipment department
- Equipment compliance preparation before grade certification reviews
- Daily equipment management oversight investigation
