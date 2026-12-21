from types import SimpleNamespace

from app.services.audit_integrity import calculate_event_hash, verify_event_chain


def make_event(sequence: int, previous: str | None, payload: str) -> SimpleNamespace:
    return SimpleNamespace(
        sequence_number=sequence,
        previous_hash=previous,
        canonical_payload=payload,
        event_hash=calculate_event_hash(previous, payload),
    )


def test_audit_chain_accepts_valid_sequence() -> None:
    first = make_event(1, None, '{"action":"created"}')
    second = make_event(2, first.event_hash, '{"action":"updated"}')
    assert verify_event_chain([first, second]) == (True, None)


def test_audit_chain_detects_modified_payload() -> None:
    first = make_event(1, None, '{"action":"created"}')
    first.canonical_payload = '{"action":"tampered"}'
    assert verify_event_chain([first]) == (False, 1)


def test_audit_chain_detects_broken_link() -> None:
    first = make_event(1, None, '{"action":"created"}')
    second = make_event(2, "f" * 64, '{"action":"updated"}')
    assert verify_event_chain([first, second]) == (False, 2)


def test_audit_chain_detects_missing_sequence() -> None:
    second = make_event(2, None, '{"action":"updated"}')
    assert verify_event_chain([second]) == (False, 2)
