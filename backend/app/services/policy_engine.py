from datetime import UTC, datetime
from typing import Any

from app.schemas.policies import PolicyRule

_MISSING = object()


def _resolve_value(facts: dict[str, Any], field: str) -> Any:
    value: Any = facts
    for part in field.split("."):
        if not isinstance(value, dict) or part not in value:
            return _MISSING
        value = value[part]
    return value


def _matches(condition: dict[str, Any], facts: dict[str, Any]) -> bool:
    actual = _resolve_value(facts, condition["field"])
    expected = condition["value"]
    operator = condition["operator"]
    if actual is _MISSING:
        return False

    if operator == "eq":
        return actual == expected
    if operator == "ne":
        return actual != expected
    if operator == "in":
        return isinstance(expected, (list, tuple, set)) and actual in expected
    if operator == "not_in":
        return isinstance(expected, (list, tuple, set)) and actual not in expected
    if operator == "contains":
        if isinstance(actual, (str, list, tuple, set, dict)):
            return expected in actual
        return False
    if operator in {"gt", "gte", "lt", "lte"}:
        if isinstance(actual, bool) or isinstance(expected, bool):
            return False
        if not isinstance(actual, (int, float)) or not isinstance(expected, (int, float)):
            return False
        return {
            "gt": actual > expected,
            "gte": actual >= expected,
            "lt": actual < expected,
            "lte": actual <= expected,
        }[operator]
    return False


def evaluate_rules(rules: list[dict[str, Any]], facts: dict[str, Any]) -> tuple[str, str | None, str]:
    for raw_rule in rules:
        rule = PolicyRule.model_validate(raw_rule)
        if all(_matches(condition.model_dump(), facts) for condition in rule.conditions):
            return rule.outcome, rule.rule_id, rule.rationale
    return "review", None, "No policy rule matched. Manual review is required."


def is_effective(effective_from: datetime | None, effective_to: datetime | None) -> bool:
    now = datetime.now(UTC)
    start = effective_from
    end = effective_to
    if start is not None and start.tzinfo is None:
        start = start.replace(tzinfo=UTC)
    if end is not None and end.tzinfo is None:
        end = end.replace(tzinfo=UTC)
    return not ((start and now < start) or (end and now >= end))
