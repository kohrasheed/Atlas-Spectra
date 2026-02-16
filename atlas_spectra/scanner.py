"""Live network scanning using nmap or masscan."""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .models import Endpoint


class ScannerError(Exception):
    """Raised when scanning fails."""
    pass


def _check_nmap() -> str | None:
    """Check if nmap is available and return path."""
    return shutil.which("nmap")


def _check_masscan() -> str | None:
    """Check if masscan is available and return path."""
    return shutil.which("masscan")


def _parse_nmap_xml(xml_path: Path) -> list[dict]:
    """Parse nmap XML output into scan records."""
    results = []
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()
        
        for host in root.findall(".//host"):
            # Get IP address
            address = host.find("address[@addrtype='ipv4']")
            if address is None:
                address = host.find("address[@addrtype='ipv6']")
            if address is None:
                continue
            
            ip = address.get("addr", "")
            if not ip:
                continue
            
            # Check if host is up
            status = host.find("status")
            if status is not None and status.get("state") != "up":
                continue
            
            # Get open ports
            ports = []
            for port in host.findall(".//port"):
                state = port.find("state")
                if state is None or state.get("state") != "open":
                    continue
                
                port_id = int(port.get("portid", 0))
                protocol = port.get("protocol", "tcp")
                
                # Get service info
                service = port.find("service")
                service_name = "unknown"
                if service is not None:
                    service_name = service.get("name", "unknown")
                
                ports.append({
                    "port": port_id,
                    "proto": protocol,
                    "status": "open",
                    "service": service_name,
                })
            
            if ports:
                results.append({
                    "ip": ip,
                    "ports": ports,
                })
    except ET.ParseError as e:
        raise ScannerError(f"Failed to parse nmap XML output: {e}")
    
    return results


def _parse_masscan_json(json_path: Path) -> list[dict]:
    """Parse masscan JSON output into scan records."""
    results = []
    try:
        with open(json_path, "r") as f:
            content = f.read().strip()
            if not content:
                return results
            # Masscan JSON is newline-delimited or array format
            if content.startswith("["):
                data = json.loads(content)
            else:
                # Newline-delimited JSON
                data = [json.loads(line) for line in content.splitlines() if line.strip()]
        
        # Group by IP
        by_ip: dict[str, list[dict]] = {}
        for record in data:
            ip = record.get("ip", "")
            if not ip:
                continue
            
            ports = record.get("ports", [])
            if ip not in by_ip:
                by_ip[ip] = []
            
            for port_info in ports:
                by_ip[ip].append({
                    "port": port_info.get("port", 0),
                    "proto": port_info.get("proto", "tcp"),
                    "status": port_info.get("status", "open"),
                    "service": port_info.get("service", {}).get("name", "unknown") if isinstance(port_info.get("service"), dict) else "unknown",
                })
        
        for ip, ports in by_ip.items():
            results.append({"ip": ip, "ports": ports})
            
    except (json.JSONDecodeError, KeyError) as e:
        raise ScannerError(f"Failed to parse masscan JSON output: {e}")
    
    return results


def run_nmap_scan(
    endpoints: list[Endpoint],
    ports: str = "1-1024",
    extra_args: list[str] | None = None,
) -> list[dict]:
    """
    Run nmap scan on the given endpoints.
    
    Args:
        endpoints: List of endpoints to scan
        ports: Port range to scan (default: 1-1024)
        extra_args: Additional nmap arguments
    
    Returns:
        List of scan records in masscan-compatible format
    """
    nmap_path = _check_nmap()
    if not nmap_path:
        raise ScannerError(
            "nmap not found. Please install nmap:\n"
            "  - Windows: https://nmap.org/download.html\n"
            "  - macOS: brew install nmap\n"
            "  - Linux: sudo apt install nmap"
        )
    
    if not endpoints:
        return []
    
    # Create target list
    targets = [ep.ip for ep in endpoints]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        xml_output = Path(tmpdir) / "scan_results.xml"
        target_file = Path(tmpdir) / "targets.txt"
        
        # Write targets to file
        target_file.write_text("\n".join(targets))
        
        # Build nmap command
        cmd = [
            nmap_path,
            "-sV",  # Service/version detection
            "-p", ports,
            "-iL", str(target_file),
            "-oX", str(xml_output),
            "--open",  # Only show open ports
            "-T4",  # Faster timing
        ]
        
        if extra_args:
            cmd.extend(extra_args)
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
            )
            
            if result.returncode != 0 and not xml_output.exists():
                raise ScannerError(f"nmap failed: {result.stderr}")
            
            if xml_output.exists():
                return _parse_nmap_xml(xml_output)
            return []
            
        except subprocess.TimeoutExpired:
            raise ScannerError("nmap scan timed out after 10 minutes")
        except FileNotFoundError:
            raise ScannerError(f"nmap not found at {nmap_path}")


def run_masscan_scan(
    endpoints: list[Endpoint],
    ports: str = "1-1024",
    rate: int = 1000,
    extra_args: list[str] | None = None,
) -> list[dict]:
    """
    Run masscan scan on the given endpoints.
    
    Args:
        endpoints: List of endpoints to scan
        ports: Port range to scan (default: 1-1024)
        rate: Packets per second (default: 1000)
        extra_args: Additional masscan arguments
    
    Returns:
        List of scan records
    """
    masscan_path = _check_masscan()
    if not masscan_path:
        raise ScannerError(
            "masscan not found. Please install masscan:\n"
            "  - Windows: Build from source or use WSL\n"
            "  - macOS: brew install masscan\n"
            "  - Linux: sudo apt install masscan"
        )
    
    if not endpoints:
        return []
    
    # Create target list
    targets = [ep.ip for ep in endpoints]
    
    with tempfile.TemporaryDirectory() as tmpdir:
        json_output = Path(tmpdir) / "scan_results.json"
        
        # Build masscan command
        cmd = [
            masscan_path,
            "-p", ports,
            "--rate", str(rate),
            "-oJ", str(json_output),
        ]
        cmd.extend(targets)
        
        if extra_args:
            cmd.extend(extra_args)
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600,  # 10 minute timeout
            )
            
            if result.returncode != 0 and not json_output.exists():
                raise ScannerError(f"masscan failed: {result.stderr}")
            
            if json_output.exists():
                return _parse_masscan_json(json_output)
            return []
            
        except subprocess.TimeoutExpired:
            raise ScannerError("masscan scan timed out after 10 minutes")
        except FileNotFoundError:
            raise ScannerError(f"masscan not found at {masscan_path}")


def run_scan(
    endpoints: list[Endpoint],
    scanner: str = "nmap",
    ports: str = "1-1024",
    rate: int = 1000,
    extra_args: list[str] | None = None,
) -> list[dict]:
    """
    Run a network scan using the specified scanner.
    
    Args:
        endpoints: List of endpoints to scan
        scanner: Scanner to use ('nmap' or 'masscan')
        ports: Port range to scan
        rate: Packets per second (masscan only)
        extra_args: Additional scanner arguments
    
    Returns:
        List of scan records
    """
    if scanner == "nmap":
        return run_nmap_scan(endpoints, ports, extra_args)
    elif scanner == "masscan":
        return run_masscan_scan(endpoints, ports, rate, extra_args)
    else:
        raise ScannerError(f"Unknown scanner: {scanner}. Use 'nmap' or 'masscan'.")


def save_scan_results(results: list[dict], output_dir: Path) -> Path:
    """Save scan results to a JSON file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / "live-scan.json"
    
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    
    return output_file


def check_scanner_availability() -> dict[str, bool]:
    """Check which scanners are available."""
    return {
        "nmap": _check_nmap() is not None,
        "masscan": _check_masscan() is not None,
    }
