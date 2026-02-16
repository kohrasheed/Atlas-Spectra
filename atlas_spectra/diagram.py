from __future__ import annotations

import re
from collections import defaultdict


def _safe_id(value: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9_]", "_", value)
    if normalized and normalized[0].isdigit():
        normalized = f"n_{normalized}"
    return normalized or "node"


def to_mermaid(consolidated: dict) -> str:
    systems = consolidated.get("systems", [])
    env_groups: dict[str, list[dict]] = defaultdict(list)
    for item in systems:
        environment = str(item.get("environment") or "unknown")
        env_groups[environment].append(item)

    lines: list[str] = ["flowchart LR", "  controller[Agent Control Plane]"]

    for environment in sorted(env_groups):
        env_id = _safe_id(f"env_{environment}")
        lines.append(f"  subgraph {env_id}[{environment}]")
        for system in env_groups[environment]:
            sys_id = _safe_id(f"sys_{system['system_id']}")
            label = f"{system['hostname']}\\n{system['ip']}"
            lines.append(f"    {sys_id}[{label}]")
            lines.append(f"    controller -->|agent| {sys_id}")

            services = system.get("open_services", [])
            for service in services:
                service_id = _safe_id(
                    f"svc_{system['system_id']}_{service.get('port')}_{service.get('protocol')}"
                )
                service_label = f"{service.get('service', 'unknown')}:{service.get('port')}/{service.get('protocol')}"
                lines.append(f"    {service_id}([{service_label}])")
                lines.append(f"    {sys_id} --> {service_id}")
        lines.append("  end")

    return "\n".join(lines) + "\n"


def to_summary_markdown(consolidated: dict) -> str:
    total = consolidated.get("total_systems", 0)
    reachable = consolidated.get("reachable_systems", 0)
    services = consolidated.get("systems_with_open_services", 0)

    rows = [
        "# Atlas Spectra Consolidated Report",
        "",
        f"- Total systems: {total}",
        f"- Reachable systems (observed in scans): {reachable}",
        f"- Systems with open services: {services}",
        "",
        "## Systems",
        "",
        "| System ID | Hostname | IP | Environment | Agent | Reachable | Open Services |",
        "|---|---|---|---|---|---|---|",
    ]

    for system in consolidated.get("systems", []):
        open_services = system.get("open_services", [])
        service_text = ", ".join(
            f"{svc.get('port')}/{svc.get('protocol')}({svc.get('service')})" for svc in open_services
        ) or "none"
        rows.append(
            "| {system_id} | {hostname} | {ip} | {environment} | {agent} | {reachable} | {services} |".format(
                system_id=system.get("system_id", ""),
                hostname=system.get("hostname", ""),
                ip=system.get("ip", ""),
                environment=system.get("environment", ""),
                agent=system.get("agent_status", "planned"),
                reachable="yes" if system.get("reachable") else "no",
                services=service_text,
            )
        )

    rows.append("")
    return "\n".join(rows)
