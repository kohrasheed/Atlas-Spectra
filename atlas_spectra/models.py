from dataclasses import dataclass


@dataclass(frozen=True)
class Endpoint:
    system_id: str
    hostname: str
    ip: str
    environment: str
    owner: str
    criticality: str
