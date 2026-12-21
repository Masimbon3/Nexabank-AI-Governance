from types import SimpleNamespace


def conclusion_allowed(conclusion: str, findings: list[SimpleNamespace]) -> bool:
    if not findings:
        return conclusion == "effective"
    if any(item.status in {"open", "in_progress"} for item in findings) and conclusion == "effective":
        return False
    return True


def test_no_findings_requires_effective_conclusion() -> None:
    assert conclusion_allowed("effective", [])
    assert not conclusion_allowed("inconclusive", [])


def test_open_findings_prevent_effective_conclusion() -> None:
    findings = [SimpleNamespace(status="open")]
    assert not conclusion_allowed("effective", findings)
    assert conclusion_allowed("effective_with_findings", findings)


def test_closed_findings_allow_effective_conclusion() -> None:
    findings = [SimpleNamespace(status="closed")]
    assert conclusion_allowed("effective", findings)
