import hashlib
from collections.abc import Sequence

from app.models.entities import AuditEvent


def calculate_event_hash(previous_hash: str | None, canonical_payload: str) -> str:
    material = f"{previous_hash or ''}{canonical_payload}".encode("utf-8")
    return hashlib.sha256(material).hexdigest()


def verify_event_chain(events: Sequence[AuditEvent]) -> tuple[bool, int | None]:
    previous_hash: str | None = None
    expected_sequence = 1
    for event in events:
        if event.sequence_number != expected_sequence:
            return False, event.sequence_number
        if event.previous_hash != previous_hash:
            return False, event.sequence_number
        calculated = calculate_event_hash(previous_hash, event.canonical_payload)
        if calculated != event.event_hash:
            return False, event.sequence_number
        previous_hash = event.event_hash
        expected_sequence += 1
    return True, None
