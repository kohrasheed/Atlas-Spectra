"""Unit tests for planner module."""

import pytest
from atlas_spectra.models import Endpoint
from atlas_spectra.planner import build_agent_rollout_plan


class TestBuildAgentRolloutPlan:
    """Tests for build_agent_rollout_plan function."""

    def test_empty_endpoints_returns_empty_waves(self):
        """Empty input should produce empty waves."""
        result = build_agent_rollout_plan([])
        
        assert result["total_systems"] == 0
        assert result["deployment_strategy"] == "progressive_wave"
        assert len(result["waves"]) == 4  # critical, high, medium, low
        for wave in result["waves"]:
            assert wave["systems"] == []

    def test_single_critical_endpoint(self):
        """Single critical endpoint goes to wave 1."""
        endpoints = [
            Endpoint(
                system_id="sys-001",
                hostname="server1",
                ip="10.0.1.1",
                environment="prod",
                owner="team-a",
                criticality="critical"
            )
        ]
        
        result = build_agent_rollout_plan(endpoints)
        
        assert result["total_systems"] == 1
        assert result["waves"][0]["label"] == "critical"
        assert result["waves"][0]["systems"] == ["sys-001"]

    def test_multiple_criticality_levels(self):
        """Endpoints are sorted into correct waves by criticality."""
        endpoints = [
            Endpoint("sys-low", "host1", "10.0.1.1", "dev", "owner1", "low"),
            Endpoint("sys-high", "host2", "10.0.1.2", "prod", "owner2", "high"),
            Endpoint("sys-critical", "host3", "10.0.1.3", "prod", "owner3", "critical"),
            Endpoint("sys-medium", "host4", "10.0.1.4", "staging", "owner4", "medium"),
        ]
        
        result = build_agent_rollout_plan(endpoints)
        
        assert result["total_systems"] == 4
        assert result["waves"][0]["systems"] == ["sys-critical"]
        assert result["waves"][1]["systems"] == ["sys-high"]
        assert result["waves"][2]["systems"] == ["sys-medium"]
        assert result["waves"][3]["systems"] == ["sys-low"]

    def test_unknown_criticality_goes_to_other_wave(self):
        """Unknown criticality values go to 'other' wave."""
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "dev", "owner1", "unknown"),
            Endpoint("sys-002", "host2", "10.0.1.2", "prod", "owner2", "priority1"),
        ]
        
        result = build_agent_rollout_plan(endpoints)
        
        # Should have 5 waves including 'other'
        assert len(result["waves"]) == 5
        other_wave = result["waves"][4]
        assert other_wave["label"] == "other"
        assert sorted(other_wave["systems"]) == ["sys-001", "sys-002"]

    def test_systems_sorted_alphabetically_within_wave(self):
        """Systems within each wave are sorted alphabetically."""
        endpoints = [
            Endpoint("sys-c", "host1", "10.0.1.1", "prod", "owner1", "critical"),
            Endpoint("sys-a", "host2", "10.0.1.2", "prod", "owner2", "critical"),
            Endpoint("sys-b", "host3", "10.0.1.3", "prod", "owner3", "critical"),
        ]
        
        result = build_agent_rollout_plan(endpoints)
        
        assert result["waves"][0]["systems"] == ["sys-a", "sys-b", "sys-c"]

    def test_case_insensitive_criticality(self):
        """Criticality matching is case-insensitive."""
        endpoints = [
            Endpoint("sys-001", "host1", "10.0.1.1", "prod", "owner1", "CRITICAL"),
            Endpoint("sys-002", "host2", "10.0.1.2", "prod", "owner2", "High"),
            Endpoint("sys-003", "host3", "10.0.1.3", "prod", "owner3", "  medium  "),
        ]
        
        result = build_agent_rollout_plan(endpoints)
        
        assert result["waves"][0]["systems"] == ["sys-001"]
        assert result["waves"][1]["systems"] == ["sys-002"]
        assert result["waves"][2]["systems"] == ["sys-003"]

    def test_generated_at_timestamp_present(self):
        """Result includes generated_at timestamp."""
        result = build_agent_rollout_plan([])
        
        assert "generated_at" in result
        assert isinstance(result["generated_at"], str)
