from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .consolidator import consolidate, to_graph_format
from .diagram import to_mermaid, to_summary_markdown
from .io_utils import read_inventory, write_json, write_text, ValidationError
from .planner import build_agent_rollout_plan


def _add_epoch_to_filename(filepath: str, epoch: int) -> str:
    """Insert epoch timestamp before the file extension."""
    path = Path(filepath)
    stem = path.stem
    suffix = path.suffix
    return str(path.parent / f"{stem}_{epoch}{suffix}")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="atlas-spectra",
        description="Agent rollout planning + authorized scan report consolidation",
    )

    parser.add_argument(
        "--inventory",
        required=True,
        help="Path to CSV inventory (system_id,hostname,ip,environment,owner,criticality)",
    )
    parser.add_argument(
        "--scan-dir",
        required=True,
        help="Directory containing masscan JSON output files (authorized scope only)",
    )
    parser.add_argument(
        "--out-json",
        default="output/consolidated-report.json",
        help="Output path for consolidated JSON report (React Flow graph format)",
    )
    parser.add_argument(
        "--out-plan",
        default="output/agent-rollout-plan.json",
        help="Output path for rollout plan JSON",
    )
    parser.add_argument(
        "--out-diagram",
        default="output/architecture.mmd",
        help="Output path for Mermaid diagram",
    )
    parser.add_argument(
        "--out-summary",
        default="output/summary.md",
        help="Output path for Markdown summary",
    )
    return parser


def _error(message: str) -> None:
    """Print error message to stderr."""
    print(f"Error: {message}", file=sys.stderr)


def main() -> int:
    parser = _build_parser()
    args = parser.parse_args()

    # Validate input paths
    inventory_path = Path(args.inventory)
    if not inventory_path.exists():
        _error(f"Inventory file not found: {args.inventory}")
        return 1
    
    scan_dir_path = Path(args.scan_dir)
    if not scan_dir_path.exists():
        _error(f"Scan directory not found: {args.scan_dir}")
        return 1
    if not scan_dir_path.is_dir():
        _error(f"Scan path is not a directory: {args.scan_dir}")
        return 1

    try:
        endpoints = read_inventory(args.inventory)
    except ValidationError as e:
        _error(str(e))
        return 1
    except Exception as e:
        _error(f"Failed to read inventory: {e}")
        return 1

    if not endpoints:
        _error("Inventory is empty - no systems to process")
        return 1

    try:
        rollout_plan = build_agent_rollout_plan(endpoints)
        consolidated = consolidate(endpoints, args.scan_dir)
    except ValidationError as e:
        _error(str(e))
        return 1
    except Exception as e:
        _error(f"Failed to process data: {e}")
        return 1

    # Convert to graph format for external application compatibility
    graph_output = to_graph_format(consolidated)
    
    diagram = to_mermaid(consolidated)
    summary = to_summary_markdown(consolidated)

    # Add epoch timestamp to output filenames
    epoch = int(time.time())
    out_plan = _add_epoch_to_filename(args.out_plan, epoch)
    out_json = _add_epoch_to_filename(args.out_json, epoch)
    out_diagram = _add_epoch_to_filename(args.out_diagram, epoch)
    out_summary = _add_epoch_to_filename(args.out_summary, epoch)

    try:
        write_json(out_plan, rollout_plan)
        write_json(out_json, graph_output)
        write_text(out_diagram, diagram)
        write_text(out_summary, summary)
    except OSError as e:
        _error(f"Failed to write output files: {e}")
        return 1

    print(f"Inventory systems: {len(endpoints)}")
    print(f"Reachable systems: {consolidated['reachable_systems']}")
    print(f"Open-service systems: {consolidated['systems_with_open_services']}")
    print(f"Graph nodes: {graph_output['metadata']['nodeCount']}")
    print(f"Graph edges: {graph_output['metadata']['edgeCount']}")
    print(f"Rollout plan: {out_plan}")
    print(f"Consolidated report: {out_json}")
    print(f"Architecture diagram: {out_diagram}")
    print(f"Summary: {out_summary}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
