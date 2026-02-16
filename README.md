# Atlas-Spectra

Atlas Spectra helps you:
- plan endpoint agent rollout across systems,
- consolidate authorized scan results for reachability and open services,
- generate an architecture diagram from consolidated findings.

## Safety Notice

Use only on assets you own or are explicitly authorized to test.

## Requirements

- Python 3.10+
- **For live scanning:** nmap or masscan installed and in PATH

## Quick Start

### Using existing scan files

```bash
python app.py --inventory examples/inventory.csv --scan-dir examples/scans
```

### Live scanning with nmap (recommended)

```bash
python app.py --inventory examples/inventory.csv --live-scan --scanner nmap --ports "22,80,443,8080"
```

### Live scanning with masscan

```bash
python app.py --inventory examples/inventory.csv --live-scan --scanner masscan --ports "1-1024" --rate 1000
```

## CLI Options

| Option | Description |
|--------|-------------|
| `--inventory` | Path to CSV inventory (required) |
| `--scan-dir` | Directory with scan JSON files (required if not using --live-scan) |
| `--live-scan` | Run live network scan instead of reading files |
| `--scanner` | Scanner to use: `nmap` or `masscan` (default: nmap) |
| `--ports` | Port range to scan (default: 1-1024). Examples: `22,80,443` or `1-65535` |
| `--rate` | Packets per second for masscan (default: 1000) |
| `--out-json` | Output path for consolidated JSON report |
| `--out-plan` | Output path for rollout plan JSON |
| `--out-diagram` | Output path for Mermaid diagram |
| `--out-summary` | Output path for Markdown summary |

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
│   ├── planner.py
│   └── scanner.py
├── examples/
│   ├── inventory.csv
│   └── scans/
└── output/
```
