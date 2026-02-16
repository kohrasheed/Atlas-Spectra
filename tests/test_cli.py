"""CLI integration tests."""

import json
import subprocess
import sys
import pytest
from pathlib import Path


def find_file_with_pattern(directory: Path, prefix: str, suffix: str) -> Path | None:
    """Find a file matching prefix_*suffix pattern (for epoch timestamps)."""
    pattern = f"{prefix}_*{suffix}"
    matches = list(directory.glob(pattern))
    return matches[0] if matches else None


class TestCLI:
    """Integration tests for the CLI."""

    def test_successful_run_with_valid_inputs(self, tmp_path):
        """CLI runs successfully with valid inventory and scans."""
        # Create valid inventory
        inventory = tmp_path / "inventory.csv"
        inventory.write_text("""system_id,hostname,ip,environment,owner,criticality
sys-001,server1,10.0.1.1,prod,team-a,critical
sys-002,server2,10.0.1.2,dev,team-b,low""")
        
        # Create valid scan
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        scan_data = [
            {"ip": "10.0.1.1", "ports": [{"port": 443, "proto": "tcp", "status": "open", "service": "https"}]}
        ]
        (scan_dir / "scan.json").write_text(json.dumps(scan_data))
        
        # Create output directory
        out_dir = tmp_path / "output"
        out_dir.mkdir()
        
        result = subprocess.run(
            [
                sys.executable, "-m", "atlas_spectra.cli",
                "--inventory", str(inventory),
                "--scan-dir", str(scan_dir),
                "--out-plan", str(out_dir / "plan.json"),
                "--out-json", str(out_dir / "report.json"),
                "--out-diagram", str(out_dir / "arch.mmd"),
                "--out-summary", str(out_dir / "summary.md"),
            ],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode == 0
        # Files have epoch timestamps appended
        assert find_file_with_pattern(out_dir, "plan", ".json") is not None
        assert find_file_with_pattern(out_dir, "report", ".json") is not None
        assert find_file_with_pattern(out_dir, "arch", ".mmd") is not None
        assert find_file_with_pattern(out_dir, "summary", ".md") is not None

    def test_missing_required_argument_fails(self, tmp_path):
        """CLI fails when required scan source is missing."""
        # Create valid inventory file first
        inventory = tmp_path / "inventory.csv"
        inventory.write_text("""system_id,hostname,ip,environment,owner,criticality
sys-001,server1,10.0.1.1,prod,team-a,critical""")
        
        result = subprocess.run(
            [sys.executable, "-m", "atlas_spectra.cli", "--inventory", str(inventory)],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode != 0
        # Either scan-dir or live-scan is required
        assert "scan-dir" in result.stderr.lower() or "live-scan" in result.stderr.lower()

    def test_invalid_inventory_file_fails(self, tmp_path):
        """CLI fails with invalid inventory file."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        result = subprocess.run(
            [
                sys.executable, "-m", "atlas_spectra.cli",
                "--inventory", str(tmp_path / "nonexistent.csv"),
                "--scan-dir", str(scan_dir),
            ],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode != 0

    def test_output_contains_expected_counts(self, tmp_path):
        """CLI output shows correct system counts."""
        # Create inventory with 2 systems
        inventory = tmp_path / "inventory.csv"
        inventory.write_text("""system_id,hostname,ip,environment,owner,criticality
sys-001,server1,10.0.1.1,prod,team-a,critical
sys-002,server2,10.0.1.2,dev,team-b,low""")
        
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        out_dir = tmp_path / "output"
        
        result = subprocess.run(
            [
                sys.executable, "-m", "atlas_spectra.cli",
                "--inventory", str(inventory),
                "--scan-dir", str(scan_dir),
                "--out-plan", str(out_dir / "plan.json"),
                "--out-json", str(out_dir / "report.json"),
                "--out-diagram", str(out_dir / "arch.mmd"),
                "--out-summary", str(out_dir / "summary.md"),
            ],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode == 0
        assert "Inventory systems: 2" in result.stdout

    def test_plan_json_has_correct_structure(self, tmp_path):
        """Generated plan JSON has expected structure."""
        inventory = tmp_path / "inventory.csv"
        inventory.write_text("""system_id,hostname,ip,environment,owner,criticality
sys-001,server1,10.0.1.1,prod,team-a,critical""")
        
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        out_dir = tmp_path / "output"
        out_dir.mkdir()
        
        subprocess.run(
            [
                sys.executable, "-m", "atlas_spectra.cli",
                "--inventory", str(inventory),
                "--scan-dir", str(scan_dir),
                "--out-plan", str(out_dir / "plan.json"),
                "--out-json", str(out_dir / "report.json"),
                "--out-diagram", str(out_dir / "arch.mmd"),
                "--out-summary", str(out_dir / "summary.md"),
            ],
            capture_output=True,
        )
        
        # Find the plan file with epoch timestamp
        plan_file = find_file_with_pattern(out_dir, "plan", ".json")
        assert plan_file is not None, "Plan file not found"
        
        plan = json.loads(plan_file.read_text())
        
        assert "generated_at" in plan
        assert "total_systems" in plan
        assert "deployment_strategy" in plan
        assert "waves" in plan
        assert plan["total_systems"] == 1

    def test_validation_error_shows_helpful_message(self, tmp_path):
        """Validation errors produce user-friendly messages."""
        # Create inventory with invalid IP
        inventory = tmp_path / "inventory.csv"
        inventory.write_text("""system_id,hostname,ip,environment,owner,criticality
sys-001,server1,not-valid-ip,prod,team-a,critical""")
        
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        result = subprocess.run(
            [
                sys.executable, "-m", "atlas_spectra.cli",
                "--inventory", str(inventory),
                "--scan-dir", str(scan_dir),
            ],
            capture_output=True,
            text=True,
        )
        
        assert result.returncode != 0
        # Should show validation error, not a traceback
        assert "Invalid IP" in result.stderr or "validation" in result.stderr.lower()
