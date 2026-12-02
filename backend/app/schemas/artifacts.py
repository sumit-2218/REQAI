"""Schemas for every AI-generated artifact. The same models validate AI output AND user edits."""
from typing import Literal

from pydantic import Field, model_validator

from app.schemas.common import HttpMethod, Lenient, NStr, Priority, Str, StrList, TestType

# ---------------------------------------------------------------- requirements


class FunctionalReqIn(Lenient):
    title: NStr
    description: Str = ""
    actor: Str = "User"
    priority: Priority = "Medium"
    category: Str = "General"
    acceptance_criteria: StrList = []


class NonFunctionalReqIn(Lenient):
    title: NStr
    description: Str = ""
    priority: Priority = "Medium"
    category: Str = "General"
    acceptance_criteria: StrList = []


class FunctionalOut(Lenient):
    requirements: list[FunctionalReqIn] = Field(min_length=1)


class NonFunctionalOut(Lenient):
    requirements: list[NonFunctionalReqIn] = Field(min_length=1)


class Actor(Lenient):
    name: NStr
    description: Str = ""


class RequirementsAnalysis(Lenient):
    project_overview: NStr
    actors: list[Actor] = []
    business_rules: StrList = []
    assumptions: StrList = []
    constraints: StrList = []
    dependencies: StrList = []
    missing_requirements: StrList = []
    potential_conflicts: StrList = []
    ambiguities: StrList = []


class ClarificationQ(Lenient):
    question: NStr
    reason: Str = ""
    suggested_answers: StrList = []


class ClarificationsOut(Lenient):
    questions: list[ClarificationQ] = Field(min_length=1)


# ---------------------------------------------------------------- technology stack


class TechChoice(Lenient):
    category: NStr
    technology: NStr
    reason: Str = ""
    advantages: StrList = []
    disadvantages: StrList = []


class Consideration(Lenient):
    factor: NStr
    note: Str = ""


class TechStack(Lenient):
    summary: Str = ""
    choices: list[TechChoice] = Field(min_length=1)
    considerations: list[Consideration] = []


# ---------------------------------------------------------------- delivery planning


class PlanningInput(Lenient):
    """Constraints supplied by the project owner before REQAI estimates delivery."""
    currency: Str = "INR"
    total_budget: float = 0
    timeline_weeks: int = 0
    team_size: int = 1
    hourly_rate: float = 0
    expected_users: Str = ""
    delivery_stage: Str = "MVP"
    platforms: StrList = []
    must_have_features: StrList = []
    later_features: StrList = []
    integrations: StrList = []
    compliance_needs: StrList = []
    notes: Str = ""


class BudgetSummary(Lenient):
    stated_budget: float = 0
    estimated_low: float = 0
    estimated_high: float = 0
    monthly_running_low: float = 0
    monthly_running_high: float = 0
    budget_gap: float = 0
    note: Str = ""


class TimelineSummary(Lenient):
    target_weeks: int = 0
    estimated_low_weeks: int = 0
    estimated_high_weeks: int = 0
    buffer_weeks: int = 0
    on_track: bool = False
    note: Str = ""


class FeaturePlan(Lenient):
    feature: NStr
    requirement_ids: StrList = []
    phase: Str = "MVP"
    effort_hours: int = 0
    cost_estimate: float = 0
    rationale: Str = ""


class Milestone(Lenient):
    name: NStr
    duration_weeks: int = 0
    outcome: Str = ""


class TeamRecommendation(Lenient):
    role: NStr
    allocation: Str = ""
    reason: Str = ""


class PlanningRisk(Lenient):
    risk: NStr
    impact: Str = "Medium"
    mitigation: Str = ""


class DeliveryPlan(Lenient):
    inputs: PlanningInput = PlanningInput()
    feasibility: Str = "Medium"
    executive_summary: Str = ""
    delivery_strategy: Str = ""
    architecture_recommendation: Str = "Modular monolith"
    architecture_reason: Str = ""
    budget: BudgetSummary = BudgetSummary()
    timeline: TimelineSummary = TimelineSummary()
    features: list[FeaturePlan] = Field(min_length=1)
    milestones: list[Milestone] = Field(min_length=1)
    team: list[TeamRecommendation] = []
    build_vs_buy: StrList = []
    risks: list[PlanningRisk] = []
    next_steps: StrList = []


# ---------------------------------------------------------------- architecture


class Component(Lenient):
    id: NStr
    name: NStr
    type: Str = "service"
    responsibility: Str = ""
    technologies: StrList = []


class Connection(Lenient):
    source: NStr
    target: NStr
    protocol: Str = ""
    description: Str = ""


class DataFlow(Lenient):
    name: NStr
    steps: StrList = []


class DeploymentNode(Lenient):
    name: NStr
    description: Str = ""
    components: StrList = []


class Architecture(Lenient):
    style: Str = ""
    summary: Str = ""
    components: list[Component] = Field(min_length=1)
    connections: list[Connection] = []
    data_flows: list[DataFlow] = []
    deployment_description: Str = ""
    deployment_nodes: list[DeploymentNode] = []


# ---------------------------------------------------------------- database design


class DbField(Lenient):
    name: NStr
    type: Str = "string"
    required: bool = False
    primary_key: bool = False
    unique: bool = False
    description: Str = ""


class DbIndex(Lenient):
    fields: StrList = []
    unique: bool = False
    reason: Str = ""


class Entity(Lenient):
    name: NStr
    description: Str = ""
    requirement_ids: StrList = []
    fields: list[DbField] = Field(min_length=1)
    indexes: list[DbIndex] = []
    constraints: StrList = []


class Relationship(Lenient):
    from_entity: NStr
    to_entity: NStr
    type: Str = "one-to-many"
    description: Str = ""
    via_field: Str = ""


class DatabaseDesign(Lenient):
    database_type: Str = "MongoDB"
    entities: list[Entity] = Field(min_length=1)
    relationships: list[Relationship] = []


# ---------------------------------------------------------------- API design


class ApiField(Lenient):
    name: NStr
    type: Str = "string"
    required: bool = False
    description: Str = ""
    location: Str = ""  # for params: path | query | header


class ApiError(Lenient):
    status: int = 400
    description: Str = ""


class Endpoint(Lenient):
    id: Str = ""
    method: HttpMethod = "GET"
    path: NStr
    summary: NStr
    description: Str = ""
    auth_required: bool = True
    requirement_ids: StrList = []
    transition_ids: StrList = []
    entities: StrList = []
    request_params: list[ApiField] = []
    request_body: list[ApiField] = []
    response_fields: list[ApiField] = []
    success_status: int = 200
    validation_rules: StrList = []
    error_responses: list[ApiError] = []


class ApiDesign(Lenient):
    title: Str = "API"
    version: Str = "1.0.0"
    base_path: Str = "/api/v1"
    auth_scheme: Str = "Bearer JWT"
    endpoints: list[Endpoint] = Field(min_length=1)


# ---------------------------------------------------------------- behavior (State -> Event -> Condition -> Action -> Next State)


class State(Lenient):
    name: NStr
    description: Str = ""
    is_final: bool = False


class Event(Lenient):
    name: NStr
    description: Str = ""


class Transition(Lenient):
    id: Str = ""
    from_state: NStr
    event: NStr
    condition: Str = ""
    action: Str = ""
    to_state: NStr
    requirement_ids: StrList = []


class BehaviorModel(Lenient):
    name: Str = "System behavior"
    initial_state: Str = ""
    states: list[State] = Field(min_length=1)
    events: list[Event] = []
    transitions: list[Transition] = Field(min_length=1)


# ---------------------------------------------------------------- test cases


class TestCase(Lenient):
    __test__ = False  # not a pytest class
    id: Str = ""
    requirement_id: NStr
    scenario: NStr
    preconditions: StrList = []
    steps: StrList = []
    expected_results: StrList = []
    priority: Priority = "Medium"
    test_type: TestType = "Functional"
    endpoint_ids: StrList = []
    transition_ids: StrList = []


class TestCases(Lenient):
    __test__ = False
    test_cases: list[TestCase] = Field(min_length=1)


# ---------------------------------------------------------------- manual / suggested traceability links


class TraceLink(Lenient):
    requirement_id: NStr
    kind: Literal["behavior", "api", "database", "test"]
    target: NStr
    source: Str = "manual"


class TraceabilityLinks(Lenient):
    links: list[TraceLink] = []


class LinkSuggestions(Lenient):
    links: list[TraceLink] = []


ARTIFACT_SCHEMAS = {
    "tech_stack": TechStack,
    "delivery_plan": DeliveryPlan,
    "architecture": Architecture,
    "database_design": DatabaseDesign,
    "api_design": ApiDesign,
    "behavior": BehaviorModel,
    "test_cases": TestCases,
    "traceability": TraceabilityLinks,
    "requirements_analysis": RequirementsAnalysis,
}

# Artifacts that become stale when requirements change
DOWNSTREAM = ["delivery_plan", "tech_stack", "architecture", "database_design", "api_design", "behavior", "test_cases"]
