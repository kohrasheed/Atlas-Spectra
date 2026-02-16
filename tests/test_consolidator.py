"""Unit tests for consolidator module."""

import json
import pytest
from pathlib import Path
from atlas_spectra.models import Endpoint
from atlas_spectra.consolidator import consolidate


class TestConsolidate:
    """Tests for consolidate function."""

    def test_empty_endpoints_and_no_scans(self, tmp_path):
        """Empty inputs produce empty results."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        result = consolidate([], str(scan_dir))
        
        assert result["total_systems"] == 0
        assert result["reachable_systems"] == 0
        assert result["systems_with_open_services"] == 0
        assert result["systems"] == []

    def test_endpoint_without_scan_data(self, tmp_path):
        """Endpoint with no matching scan data shows as not reachable."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        assert result["total_systems"] == 1
        assert result["reachable_systems"] == 0
        assert result["systems"][0]["reachable"] is False
        assert result["systems"][0]["open_services"] == []

    def test_endpoint_with_matching_scan(self, tmp_path):
        """Endpoint with matching scan data is marked reachable."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        # Create scan file with matching IP
        scan_data = [
            {
                "ip": "10.0.1.1",
                "ports": [
                    {"port": 443, "proto": "tcp", "status": "open", "service": "https"}
                ]
            }
        ]
        (scan_dir / "scan.json").write_text(json.dumps(scan_data))
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        assert result["reachable_systems"] == 1
        assert result["systems_with_open_services"] == 1
        assert result["systems"][0]["reachable"] is True
        assert len(result["systems"][0]["open_services"]) == 1
        assert result["systems"][0]["open_services"][0]["port"] == 443

    def test_multiple_scan_files_merged(self, tmp_path):
        """Multiple scan files are merged correctly."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        # Create first scan file
        scan1 = [{"ip": "10.0.1.1", "ports": [{"port": 22, "proto": "tcp", "status": "open", "service": "ssh"}]}]
        (scan_dir / "scan-1.json").write_text(json.dumps(scan1))
        
        # Create second scan file
        scan2 = [{"ip": "10.0.1.1", "ports": [{"port": 443, "proto": "tcp", "status": "open", "service": "https"}]}]
        (scan_dir / "scan-2.json").write_text(json.dumps(scan2))
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        # Should have both services
        services = result["systems"][0]["open_services"]
        assert len(services) == 2
        ports = [s["port"] for s in services]
        assert 22 in ports
        assert 443 in ports

    def test_closed_ports_excluded(self, tmp_path):
        """Ports with status other than 'open' are excluded."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        scan_data = [
            {
                "ip": "10.0.1.1",
                "ports": [
                    {"port": 22, "proto": "tcp", "status": "open", "service": "ssh"},
                    {"port": 23, "proto": "tcp", "status": "closed", "service": "telnet"},
                    {"port": 25, "proto": "tcp", "status": "filtered", "service": "smtp"}
                ]
            }
        ]
        (scan_dir / "scan.json").write_text(json.dumps(scan_data))
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        services = result["systems"][0]["open_services"]
        assert len(services) == 1
        assert services[0]["port"] == 22

    def test_agent_status_defaults_to_planned(self, tmp_path):
        """All systems have agent_status set to 'planned'."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        assert result["systems"][0]["agent_status"] == "planned"

    def test_services_sorted_by_port(self, tmp_path):
        """Open services are sorted by port number."""
        scan_dir = tmp_path / "scans"
        scan_dir.mkdir()
        
        scan_data = [
            {
                "ip": "10.0.1.1",
                "ports": [
                    {"port": 8080, "proto": "tcp", "status": "open", "service": "http-alt"},
                    {"port": 22, "proto": "tcp", "status": "open", "service": "ssh"},
                    {"port": 443, "proto": "tcp", "status": "open", "service": "https"}
                ]
            }
        ]
        (scan_dir / "scan.json").write_text(json.dumps(scan_data))
        
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "critical")
        ]
        
        result = consolidate(endpoints, str(scan_dir))
        
        services = result["systems"][0]["open_services"]
        ports = [s["port"] for s in services]
        assert ports == [22, 443, 8080]
