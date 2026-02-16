from __future__ import annotations

import csv
import ipaddress
import json
from pathlib import Path
from typing import Any

from .models import Endpoint


class ValidationError(Exception):
    """Raised when input validation fails."""

    pass


def _validate_ip(ip: str, row_num: int, system_id: str) -> None:
    """Validate IP address format."""
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise ValidationError(
            f"Row {row_num}: Invalid IP address '{ip}' for system_id '{system_id}'"
        )


def _validate_required_fields(row: dict, row_num: int) -> list[str]:
    """Check for empty required fields and return list of errors."""
    errors = []
    required_fields = ["system_id", "hostname", "ip", "environment", "owner", "criticality"]
    for field in required_fields:
        value = (row.get(field) or "").strip()
        if not value:
            errors.append(f"Row {row_num}: Required field '{field}' is empty")
    return errors


def read_inventory(path: str | Path) -> list[Endpoint]:
    records: list[Endpoint] = []
    seen_system_ids: dict[str, int] = {}
    errors: list[str] = []

    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"system_id", "hostname", "ip", "environment", "owner", "criticality"}
        missing = required - set(reader.fieldnames or [])
        if missing:
            names = ", ".join(sorted(missing))
            raise ValidationError(f"Inventory is missing required columns: {names}")

        for row_num, row in enumerate(reader, start=2):  # start=2 accounts for header
            # Validate required fields are not empty
            field_errors = _validate_required_fields(row, row_num)
            errors.extend(field_errors)
            if field_errors:
                continue  # Skip further validation for this row

            system_id = (row.get("system_id") or "").strip()
            ip = (row.get("ip") or "").strip()

            # Check for duplicate system_id
            if system_id in seen_system_ids:
                errors.append(
                    f"Row {row_num}: Duplicate system_id '{system_id}' "
                    f"(first seen at row {seen_system_ids[system_id]})"
                )
            else:
                seen_system_ids[system_id] = row_num

            # Validate IP format
            try:
                _validate_ip(ip, row_num, system_id)
            except ValidationError as e:
                errors.append(str(e))
                continue

            records.append(
                Endpoint(
                    system_id=system_id,
                    hostname=(row.get("hostname") or "").strip(),
                    ip=ip,
                    environment=(row.get("environment") or "").strip(),
                    owner=(row.get("owner") or "").strip(),
                    criticality=(row.get("criticality") or "").strip(),
                )
            )

    if errors:
        error_msg = "Inventory validation failed:\n" + "\n".join(f"  - {e}" for e in errors)
        raise ValidationError(error_msg)

    return records


def _validate_scan_record(record: dict, file_path: Path, record_idx: int) -> list[str]:
    """Validate a single scan record against expected schema."""
    errors = []
    
    # Check for required 'ip' field
    ip = record.get("ip")
    if ip is None:
        errors.append(f"{file_path.name}[{record_idx}]: Missing required 'ip' field")
    elif not isinstance(ip, str):
        errors.append(f"{file_path.name}[{record_idx}]: 'ip' must be a string, got {type(ip).__name__}")
    else:
        try:
            ipaddress.ip_address(ip.strip())
        except ValueError:
            errors.append(f"{file_path.name}[{record_idx}]: Invalid IP address '{ip}'")
    
    # Validate 'ports' field if present
    ports = record.get("ports")
    if ports is not None:
        if not isinstance(ports, list):
            errors.append(f"{file_path.name}[{record_idx}]: 'ports' must be a list, got {type(ports).__name__}")
        else:
            for port_idx, port_entry in enumerate(ports):
                if not isinstance(port_entry, dict):
                    errors.append(f"{file_path.name}[{record_idx}].ports[{port_idx}]: Must be an object")
                    continue
                
                port_num = port_entry.get("port")
                if port_num is None:
                    errors.append(f"{file_path.name}[{record_idx}].ports[{port_idx}]: Missing 'port' field")
                elif not isinstance(port_num, int):
                    errors.append(f"{file_path.name}[{record_idx}].ports[{port_idx}]: 'port' must be integer")
                elif port_num < 1 or port_num > 65535:
                    errors.append(f"{file_path.name}[{record_idx}].ports[{port_idx}]: Invalid port number {port_num}")
    
    return errors


def read_masscan_json(path: str | Path, strict: bool = True) -> list[dict[str, Any]]:
    """Read and validate masscan JSON output.
    
    Args:
        path: Path to JSON file
        strict: If True, raise ValidationError on schema violations. If False, skip invalid records.
    """
    file_path = Path(path)
    content = file_path.read_text(encoding="utf-8").strip()
    if not content:
        return []

    records: list[dict] = []
    
    try:
        parsed = json.loads(content)
        if isinstance(parsed, list):
            records = [item for item in parsed if isinstance(item, dict)]
        elif isinstance(parsed, dict):
            records = [parsed]
    except json.JSONDecodeError as e:
        # Try line-by-line parsing
        for line_num, line in enumerate(content.splitlines(), start=1):
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
                if isinstance(data, dict):
                    records.append(data)
            except json.JSONDecodeError:
                if strict:
                    raise ValidationError(f"{file_path.name}: Invalid JSON at line {line_num}")
                continue

    # Validate all records
    all_errors: list[str] = []
    valid_records: list[dict] = []
    
    for idx, record in enumerate(records):
        record_errors = _validate_scan_record(record, file_path, idx)
        if record_errors:
            all_errors.extend(record_errors)
            if not strict:
                continue  # Skip invalid record in non-strict mode
        valid_records.append(record)
    
    if strict and all_errors:
        error_msg = f"Scan file validation failed:\n" + "\n".join(f"  - {e}" for e in all_errors)
        raise ValidationError(error_msg)
    
    return valid_records if strict else valid_records


def write_json(path: str | Path, payload: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def write_text(path: str | Path, content: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
