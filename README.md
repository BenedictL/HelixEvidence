HelixEvidence is a modular gene therapy research agent that automates the interpretation of genetic variants.

Given a gene or variant as input, the system:
- Fetches structured evidence from Ensembl, ClinVar, and gnomAD APIs
- Aggregates and normalizes genomic annotations
- Compiles population frequency, clinical significance, and functional evidence
- Generates an LLM-based structured research summary
- Exports a reproducible Markdown report

The pipeline is orchestrated using n8n for modular workflow automation and extensibility.

This project aims to support translational genomics, clinical bioinformatics research, and gene therapy investigation workflows.
