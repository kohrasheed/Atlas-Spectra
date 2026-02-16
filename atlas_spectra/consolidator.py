from __future__ import annotations

import time
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from .io_utils import read_masscan_json
from .models import Endpoint


def _extract_open_services(scan_rows: list[dict]) -> dict[str, list[dict]]:
    by_ip: dict[str, list[dict]] = defaultdict(list)
    for row in scan_rows:
        ip = str(row.get("ip") or "").strip()
        if not ip:
            continue

        ports = row.get("ports")
        if not isinstance(ports, list):
            continue

        for port_data in ports:
            if not isinstance(port_data, dict):
                continue
            status = str(port_data.get("status") or "").lower()
            if status and status != "open":
                continue

            port = int(port_data.get("port", 0) or 0)
            protocol = str(port_data.get("proto") or "tcp").lower()
            service = str(port_data.get("service") or "unknown").lower()
            if port <= 0:
                continue

            by_ip[ip].append(
                {
                    "port": port,
                    "protocol": protocol,
                    "service": service,
                    "status": "open",
                }
            )

    for ip in by_ip:
        by_ip[ip] = sorted(by_ip[ip], key=lambda item: (item["port"], item["protocol"]))
    return by_ip


def _get_node_type(hostname: str, services: list[dict]) -> str:
    """Determine node type based on hostname and services."""
    hostname_lower = hostname.lower()
    service_names = [s.get("service", "").lower() for s in services]
    ports = [s.get("port", 0) for s in services]
    
    # Database detection
    if any(kw in hostname_lower for kw in ["db", "database", "mysql", "postgres", "mongo"]):
        return "database"
    if any(s in service_names for s in ["postgres", "mysql", "mongodb", "redis", "oracle"]):
        return "database"
    if any(p in ports for p in [3306, 5432, 27017, 6379, 1521]):
        return "database"
    
    # Web server detection
    if any(kw in hostname_lower for kw in ["web", "nginx", "apache", "www"]):
        return "web-server"
    if any(s in service_names for s in ["http", "https", "nginx", "apache"]):
        return "web-server"
    if any(p in ports for p in [80, 443, 8080, 8443]):
        return "web-server"
    
    # API/App server detection
    if any(kw in hostname_lower for kw in ["api", "app", "service"]):
        return "app-server"
    
    # Worker/Background job detection
    if any(kw in hostname_lower for kw in ["worker", "job", "queue", "celery"]):
        return "app-server"
    
    return "app-server"  # Default


def _get_zone(environment: str) -> str:
    """Map environment to security zone."""
    env_lower = environment.lower()
    if env_lower in ["prod", "production"]:
        return "Internal"
    if env_lower in ["staging", "stage", "stg"]:
        return "DMZ"
    if env_lower in ["dev", "development", "test"]:
        return "Development"
    return "Internal"


def _get_encryption(service: str, port: int) -> str:
    """Determine encryption based on service/port."""
    encrypted_services = ["https", "ssh", "sftp", "ssl", "tls"]
    encrypted_ports = [443, 22, 8443, 465, 993, 995]
    
    if service.lower() in encrypted_services or port in encrypted_ports:
        return "TLS"
    return "None"


def consolidate(endpoints: list[Endpoint], scan_dir: str | Path) -> dict:
    scan_path = Path(scan_dir)
    all_rows: list[dict] = []

    if scan_path.exists() and scan_path.is_dir():
        for file in sorted(scan_path.glob("*.json")):
            all_rows.extend(read_masscan_json(file))

    return consolidate_from_records(endpoints, all_rows)


def consolidate_from_records(endpoints: list[Endpoint], scan_records: list[dict]) -> dict:
    """Consolidate endpoints with scan records directly (for live scanning)."""
    services_by_ip = _extract_open_services(scan_records)

    systems: list[dict] = []
    reachable = 0
    with_open_services = 0

    for endpoint in endpoints:
        open_services = services_by_ip.get(endpoint.ip, [])
        is_reachable = endpoint.ip in services_by_ip
        reachable += 1 if is_reachable else 0
        with_open_services += 1 if open_services else 0

        systems.append(
            {
                "system_id": endpoint.system_id,
                "hostname": endpoint.hostname,
                "ip": endpoint.ip,
                "environment": endpoint.environment,
                "owner": endpoint.owner,
                "criticality": endpoint.criticality,
                "agent_status": "planned",
                "reachable": is_reachable,
                "open_services": open_services,
            }
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "total_systems": len(endpoints),
        "reachable_systems": reachable,
        "systems_with_open_services": with_open_services,
        "systems": systems,
    }


def to_graph_format(consolidated: dict) -> dict:
    """Convert consolidated report to React Flow graph format."""
    systems = consolidated.get("systems", [])
    
    nodes: list[dict] = []
    edges: list[dict] = []
    
    # Layout configuration
    start_x = 100
    start_y = 100
    x_spacing = 250
    y_spacing = 150
    cols = 3
    
    # Add Agent Control Plane as central node
    controller_id = "controller"
    nodes.append({
        "id": controller_id,
        "type": "custom",
        "position": {"x": start_x + x_spacing, "y": 0},
        "data": {
            "type": "app-server",
            "label": "Agent Control Plane",
            "zone": "Management"
        },
        "measured": {"width": 180, "height": 82}
    })
    
    # Create nodes for each system
    for idx, system in enumerate(systems):
        node_id = str(idx + 1)
        col = idx % cols
        row = idx // cols
        
        x = start_x + (col * x_spacing)
        y = start_y + (row * y_spacing)
        
        node_type = _get_node_type(
            system.get("hostname", ""),
            system.get("open_services", [])
        )
        zone = _get_zone(system.get("environment", ""))
        
        nodes.append({
            "id": node_id,
            "type": "custom",
            "position": {"x": x, "y": y},
            "data": {
                "type": node_type,
                "label": system.get("hostname", f"System-{node_id}"),
                "zone": zone,
                "ip": system.get("ip", ""),
                "environment": system.get("environment", ""),
                "criticality": system.get("criticality", ""),
                "owner": system.get("owner", ""),
                "system_id": system.get("system_id", "")
            },
            "measured": {"width": 150, "height": 82}
        })
        
        # Create edge from controller to each reachable system
        if system.get("reachable"):
            open_services = system.get("open_services", [])
            
            # Create edge with first service as primary, or SSH/agent port
            primary_service = None
            for svc in open_services:
                if svc.get("port") == 22:
                    primary_service = svc
                    break
            if not primary_service and open_services:
                primary_service = open_services[0]
            
            if primary_service:
                port = primary_service.get("port", 0)
                service_name = primary_service.get("service", "unknown").upper()
                protocol = primary_service.get("protocol", "tcp").upper()
                encryption = _get_encryption(
                    primary_service.get("service", ""),
                    port
                )
                
                edges.append({
                    "id": f"e{controller_id}-{node_id}",
                    "source": controller_id,
                    "target": node_id,
                    "label": f"{service_name}:{port}",
                    "type": "smoothstep",
                    "markerEnd": {
                        "type": "arrowclosed",
                        "width": 20,
                        "height": 20
                    },
                    "style": {
                        "stroke": "#22c55e" if encryption == "TLS" else "#ef4444",
                        "strokeWidth": 2
                    },
                    "data": {
                        "protocol": protocol,
                        "port": port,
                        "encryption": encryption,
                        "sourceLabel": "Agent Control Plane",
                        "targetLabel": system.get("hostname", "")
                    }
                })
            
            # Create additional edges for each service (if more than one)
            for svc_idx, svc in enumerate(open_services):
                if svc == primary_service:
                    continue
                    
                port = svc.get("port", 0)
                service_name = svc.get("service", "unknown").upper()
                protocol = svc.get("protocol", "tcp").upper()
                encryption = _get_encryption(svc.get("service", ""), port)
                
                edges.append({
                    "id": f"e{controller_id}-{node_id}-svc{svc_idx}",
                    "source": controller_id,
                    "target": node_id,
                    "label": f"{service_name}:{port}",
                    "type": "smoothstep",
                    "markerEnd": {
                        "type": "arrowclosed",
                        "width": 20,
                        "height": 20
                    },
                    "style": {
                        "stroke": "#22c55e" if encryption == "TLS" else "#ef4444",
                        "strokeWidth": 1.5
                    },
                    "data": {
                        "protocol": protocol,
                        "port": port,
                        "encryption": encryption,
                        "sourceLabel": "Agent Control Plane",
                        "targetLabel": system.get("hostname", "")
                    }
                })
    
    return {
        "version": "0.2.0",
        "timestamp": int(time.time() * 1000),
        "nodes": nodes,
        "edges": edges,
        "customComponents": [],
        "findings": [],
        "attackPaths": [],
        "metadata": {
            "nodeCount": len(nodes),
            "edgeCount": len(edges),
            "theme": "true",
            "totalSystems": consolidated.get("total_systems", 0),
            "reachableSystems": consolidated.get("reachable_systems", 0),
            "systemsWithOpenServices": consolidated.get("systems_with_open_services", 0)
        }
    }
