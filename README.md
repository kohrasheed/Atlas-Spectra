# Atlas-Spectra

Atlas Spectra helps you:
- plan endpoint agent rollout across systems,
- consolidate authorized scan results for reachability and open services,
- generate an architecture diagram from consolidated findings.

## Safety Notice

Use only on assets you own or are explicitly authorized to test.

## Requirements

- Python 3.10+

## Quick Start

Run from the repository root:

```bash
python3 app.py \
  --inventory examples/inventory.csv \
  --scan-dir examples/scans \
  --out-plan output/agent-rollout-plan.json \
  --out-json output/consolidated-report.json \
  --out-diagram output/architecture.mmd \
  --out-summary output/summary.md
```

## Inputs

### Inventory CSV (required)

Required columns:
- `system_id`
- `hostname`
- `ip`
- `environment`
- `owner`
- `criticality`

Example file: `examples/inventory.csv`

### Scan JSON directory (required)

Pass a folder containing one or more `*.json` files to `--scan-dir`.
Each record supports masscan-like fields:

```json
{
  "ip": "10.0.1.10",
  "ports": [
    {"port": 443, "proto": "tcp", "status": "open", "service": "https"}
  ]
}
```

Example folder: `examples/scans`

## Outputs

The command generates:
- `output/agent-rollout-plan.json` (deployment waves)
- `output/consolidated-report.json` (system-level findings)
- `output/architecture.mmd` (Mermaid architecture diagram)
- `output/summary.md` (human-readable report)

## Project Layout

```text
.
├── app.py
├── atlas_spectra/
│   ├── cli.py
│   ├── consolidator.py
│   ├── diagram.py
│   ├── io_utils.py
│   ├── models.py
│   └── planner.py
├── examples/
│   ├── inventory.csv
│   └── scans/
└── output/
```
