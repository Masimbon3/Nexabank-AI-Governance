from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


PolicyStatus = Literal["draft", "active", "suspended", "retired"]
Severity = Literal["low", "medium", "high", "critical"]
RuleOutcome = Literal["allow", "deny", "require_approval", "review"]
Operator = Literal["eq", "ne", "in", "not_in", "gt", "gte", "lt", "lte", "contains"]


class PolicyCondition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z][a-zA-Z0-9_.-]*$")
    operator: Operator
    value: Any


class PolicyRule(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$")
    conditions: list[PolicyCondition] = Field(min_length=1, max_length=50)
    outcome: RuleOutcome
    rationale: str = Field(min_length=1, max_length=1000)


class PolicyDefinition(BaseModel):
    description: str = Field(min_length=1, max_length=5000)
    severity: Severity = "medium"
    rules: list[PolicyRule] = Field(min_length=1, max_length=100)
    effective_from: datetime | None = None
    effective_to: datetime | None = None

    @model_validator(mode="after")
    def validate_effective_window(self):
        if self.effective_from and self.effective_to and self.effective_to <= self.effective_from:
            raise ValueError("effective_to must be later than effective_from")
        rule_ids = [rule.rule_id for rule in self.rules]
        if len(rule_ids) != len(set(rule_ids)):
            raise ValueError("rule_id values must be unique within a policy version")
        return self


class PolicyCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    domain: str = Field(min_length=2, max_length=100)
    industry_pack: str | None = Field(default=None, max_length=100)
    owner: str = Field(min_length=2, max_length=200)
    version: PolicyDefinition


class PolicyVersionCreate(PolicyDefinition):
    pass


class PolicyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    domain: str
    industry_pack: str | None
    owner: str
    status: PolicyStatus
    active_version: int | None
    created_by: str
    created_at: datetime


class PolicyVersionRead(BaseModel):
    id: UUID
    policy_id: UUID
    version: int
    description: str
    severity: Severity
    rules: list[PolicyRule]
    status: Literal["draft", "active", "retired"]
    effective_from: datetime | None
    effective_to: datetime | None
    created_by: str
    created_at: datetime


class PolicyEvaluationRequest(BaseModel):
    facts: dict[str, Any] = Field(max_length=200)


class PolicyEvaluationRead(BaseModel):
    policy_id: UUID
    version: int
    outcome: Literal["allow", "deny", "require_approval", "review", "not_applicable"]
    matched_rule_id: str | None
    rationale: str
    facts_digest: str
