from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from .consolidator import consolidate, consolidate_from_records, to_graph_format
from .diagram import to_mermaid, to_summary_markdown
from .io_utils import read_inventory, write_json, write_text, ValidationError
from .planner import build_agent_rollout_plan
from .scanner import run_scan, save_scan_results, check_scanner_availability, ScannerError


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
        help="Directory containing masscan/nmap JSON output files (required if not using --live-scan)",
    )
    parser.add_argument(
        "--live-scan",
        action="store_true",
        help="Run live network scan on inventory systems instead of reading from files",
    )
    parser.add_argument(
        "--scanner",
        choices=["nmap", "masscan"],
        default="nmap",
        help="Scanner to use for live scanning (default: nmap)",
    )
    parser.add_argument(
        "--ports",
        default="1-1024",
        help="Port range to scan (default: 1-1024). Examples: '22,80,443' or '1-65535'",
    )
    parser.add_argument(
        "--rate",
        type=int,
        default=1000,
        help="Packets per second for masscan (default: 1000)",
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
    
    # Validate scan source
    if not args.live_scan and not args.scan_dir:
        _error("Either --scan-dir or --live-scan is required")
        return 1
    
    if not args.live_scan:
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

    # Handle live scanning
    scan_records = None
    if args.live_scan:
        # Check scanner availability
        available = check_scanner_availability()
        if not available.get(args.scanner):
            _error(f"{args.scanner} is not installed or not in PATH")
            return 1
        
        print(f"Running {args.scanner} scan on {len(endpoints)} systems...")
        print(f"Ports: {args.ports}")
        
        try:
            scan_records = run_scan(
                endpoints,
                scanner=args.scanner,
                ports=args.ports,
                rate=args.rate,
            )
            print(f"Scan complete. Found {len(scan_records)} hosts with open ports.")
            
            # Save scan results
            output_dir = Path(args.out_json).parent
            scan_file = save_scan_results(scan_records, output_dir)
            print(f"Scan results saved: {scan_file}")
            
        except ScannerError as e:
            _error(str(e))
            return 1

    try:
        rollout_plan = build_agent_rollout_plan(endpoints)
        
        if scan_records is not None:
            # Use live scan results
            consolidated = consolidate_from_records(endpoints, scan_records)
        else:
            # Use scan files from directory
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
