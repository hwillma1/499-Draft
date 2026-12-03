# Source Code

This folder contains all code, scripts, and technical prototypes developed by the team.

## What goes here
- Application code, scripts, or notebooks
- Data pipeline or data-processing scripts
- Model training/evaluation code (if applicable)
- Configuration files needed to run the code
## What does NOT go here
- Final written deliverables (those belong in `/docs`)
- Large datasets — use `/data` (or an external storage link) instead, and reference the location in your Data Management Plan

## Suggested structure
Organize this folder however fits your project. A simple starting structure might look like:

```text
src/
├── data_pipeline/
│   └── clean_data.py
├── models/
│   └── baseline_model.py
├── notebooks/
│   └── exploration.ipynb
└── requirements.txt
