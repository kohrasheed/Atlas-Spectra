from __future__ import annotations

from datetime import UTC, datetime

from .models import Endpoint


def build_agent_rollout_plan(endpoints: list[Endpoint]) -> dict:
    waves = {"critical": [], "high": [], "medium": [], "low": [], "other": []}

    for endpoint in endpoints:
        level = endpoint.criticality.strip().lower()
        if level in waves:
            waves[level].append(endpoint.system_id)
        else:
            waves["other"].append(endpoint.system_id)

    ordered_waves = [
        {"wave": 1, "label": "critical", "systems": sorted(waves["critical"])},
        {"wave": 2, "label": "high", "systems": sorted(waves["high"])},
        {"wave": 3, "label": "medium", "systems": sorted(waves["medium"])},
        {"wave": 4, "label": "low", "systems": sorted(waves["low"])},
    ]

    if waves["other"]:
        ordered_waves.append({"wave": 5, "label": "other", "systems": sorted(waves["other"])})

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "total_systems": len(endpoints),
        "deployment_strategy": "progressive_wave",
        "waves": ordered_waves,
    }
