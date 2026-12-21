from app.services.policy_engine import evaluate_rules, is_effective


def test_evaluation_returns_first_matching_rule() -> None:
    rules = [
        {
            "rule_id": "high-value",
            "conditions": [{"field": "transaction.amount", "operator": "gt", "value": 1000}],
            "outcome": "require_approval",
            "rationale": "High value requires approval.",
        },
        {
            "rule_id": "normal",
            "conditions": [{"field": "transaction.amount", "operator": "lte", "value": 1000}],
            "outcome": "allow",
            "rationale": "Within the standard threshold.",
        },
    ]
    result = evaluate_rules(rules, {"transaction": {"amount": 1200}})
    assert result == ("require_approval", "high-value", "High value requires approval.")


def test_unmatched_facts_default_to_review() -> None:
    result = evaluate_rules(
        [{"rule_id": "one", "conditions": [{"field": "region", "operator": "eq", "value": "EU"}],
          "outcome": "allow", "rationale": "EU permitted."}],
        {"region": "ZA"},
    )
    assert result[0] == "review"
    assert result[1] is None


def test_invalid_numeric_comparison_fails_closed() -> None:
    result = evaluate_rules(
        [{"rule_id": "one", "conditions": [{"field": "amount", "operator": "gt", "value": 10}],
          "outcome": "allow", "rationale": "Threshold met."}],
        {"amount": "100"},
    )
    assert result[0] == "review"


def test_policy_effective_window() -> None:
    from datetime import UTC, datetime, timedelta

    assert is_effective(datetime.now(UTC) - timedelta(days=1), None)
    assert not is_effective(datetime.now(UTC) + timedelta(days=1), None)


def test_missing_fact_does_not_match_negative_operator() -> None:
    result = evaluate_rules(
        [
            {
                "rule_id": "not-blocked",
                "conditions": [{"field": "region", "operator": "ne", "value": "blocked"}],
                "outcome": "allow",
                "rationale": "Region is not blocked.",
            }
        ],
        {},
    )
    assert result[0] == "review"
    assert result[1] is None
