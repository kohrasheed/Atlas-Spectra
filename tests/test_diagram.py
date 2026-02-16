"""Unit tests for diagram module."""

import pytest
from atlas_spectra.diagram import to_mermaid, to_summary_markdown


class TestToMermaid:
    """Tests for to_mermaid function."""

    def test_empty_systems_produces_minimal_diagram(self):
        """Empty systems list produces diagram with just controller."""
        consolidated = {
            "systems": [],
            "total_systems": 0,
            "reachable_systems": 0,
            "systems_with_open_services": 0
        }
        
        result = to_mermaid(consolidated)
        
        assert "flowchart LR" in result
        assert "controller[Agent Control Plane]" in result

    def test_single_system_in_environment(self):
        """Single system is placed in its environment subgraph."""
        consolidated = {
            "systems": [
                {
                    "system_id": "sys-001",
                    "hostname": "server1",
                    "ip": "10.0.1.1",
                    "environment": "prod",
                    "owner": "team-a",
                    "criticality": "critical",
                    "open_services": []
                }
            ]
        }
        
        result = to_mermaid(consolidated)
        
        assert "subgraph env_prod[prod]" in result
        assert "sys_sys_001[server1" in result
        assert "controller -->|agent| sys_sys_001" in result

    def test_system_with_open_services(self):
        """Open services are shown as nodes connected to system."""
        consolidated = {
            "systems": [
                {
                    "system_id": "sys-001",
                    "hostname": "server1",
                    "ip": "10.0.1.1",
                    "environment": "prod",
                    "owner": "team-a",
                    "criticality": "critical",
                    "open_services": [
                        {"port": 443, "protocol": "tcp", "service": "https", "status": "open"}
                    ]
                }
            ]
        }
        
        result = to_mermaid(consolidated)
        
        assert "https:443/tcp" in result
        assert "svc_sys_001_443_tcp" in result

    def test_multiple_environments_grouped(self):
        """Systems are grouped by environment in subgraphs."""
        consolidated = {
            "systems": [
                {"system_id": "sys-001", "hostname": "h1", "ip": "10.0.1.1", "environment": "prod", "open_services": []},
                {"system_id": "sys-002", "hostname": "h2", "ip": "10.0.1.2", "environment": "dev", "open_services": []},
                {"system_id": "sys-003", "hostname": "h3", "ip": "10.0.1.3", "environment": "prod", "open_services": []},
            ]
        }
        
        result = to_mermaid(consolidated)
        
        assert "subgraph env_prod[prod]" in result
        assert "subgraph env_dev[dev]" in result
        # Both prod systems should be in the prod subgraph
        assert result.count("env_prod") == 1  # subgraph declaration only

    def test_special_characters_in_ids_sanitized(self):
        """Special characters in IDs are sanitized for Mermaid compatibility."""
        consolidated = {
            "systems": [
                {
                    "system_id": "sys-001.test",
                    "hostname": "server-1",
                    "ip": "10.0.1.1",
                    "environment": "prod-east",
                    "open_services": []
                }
            ]
        }
        
        result = to_mermaid(consolidated)
        
        # Should not contain problematic characters in node IDs
        assert "sys_sys_001_test" in result
        assert "env_prod_east" in result


class TestToSummaryMarkdown:
    """Tests for to_summary_markdown function."""

    def test_empty_systems_shows_zero_counts(self):
        """Empty systems list shows zero in all counts."""
        consolidated = {
            "total_systems": 0,
            "reachable_systems": 0,
            "systems_with_open_services": 0,
            "systems": []
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "Total systems: 0" in result
        assert "Reachable systems" in result
        assert "Systems with open services: 0" in result

    def test_markdown_table_headers_present(self):
        """Markdown table has correct headers."""
        consolidated = {
            "total_systems": 0,
            "reachable_systems": 0,
            "systems_with_open_services": 0,
            "systems": []
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "| System ID | Hostname | IP | Environment | Agent | Reachable | Open Services |" in result

    def test_system_row_formatted_correctly(self):
        """System data is formatted correctly in table row."""
        consolidated = {
            "total_systems": 1,
            "reachable_systems": 1,
            "systems_with_open_services": 1,
            "systems": [
                {
                    "system_id": "sys-001",
                    "hostname": "server1",
                    "ip": "10.0.1.1",
                    "environment": "prod",
                    "owner": "team-a",
                    "criticality": "critical",
                    "agent_status": "planned",
                    "reachable": True,
                    "open_services": [
                        {"port": 443, "protocol": "tcp", "service": "https"}
                    ]
                }
            ]
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "| sys-001 |" in result
        assert "| server1 |" in result
        assert "| 10.0.1.1 |" in result
        assert "| prod |" in result
        assert "| yes |" in result
        assert "443/tcp(https)" in result

    def test_unreachable_system_shows_no(self):
        """Unreachable systems show 'no' in reachable column."""
        consolidated = {
            "total_systems": 1,
            "reachable_systems": 0,
            "systems_with_open_services": 0,
            "systems": [
                {
                    "system_id": "sys-001",
                    "hostname": "server1",
                    "ip": "10.0.1.1",
                    "environment": "prod",
                    "agent_status": "planned",
                    "reachable": False,
                    "open_services": []
                }
            ]
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "| no |" in result

    def test_no_services_shows_none(self):
        """Systems with no open services show 'none'."""
        consolidated = {
            "total_systems": 1,
            "reachable_systems": 0,
            "systems_with_open_services": 0,
            "systems": [
                {
                    "system_id": "sys-001",
                    "hostname": "server1",
                    "ip": "10.0.1.1",
                    "environment": "prod",
                    "agent_status": "planned",
                    "reachable": False,
                    "open_services": []
                }
            ]
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "| none |" in result

    def test_report_title_present(self):
        """Report has correct title."""
        consolidated = {
            "total_systems": 0,
            "reachable_systems": 0,
            "systems_with_open_services": 0,
            "systems": []
        }
        
        result = to_summary_markdown(consolidated)
        
        assert "# Atlas Spectra Consolidated Report" in result
