export type Role = 'user' | 'admin'
export type Priority = 'High' | 'Medium' | 'Low'
export type ReqStatus = 'draft' | 'approved' | 'rejected'

export interface User { id: string; name: string; email: string; role: Role; is_active: boolean; organization: string; bio: string; created_at?: string; last_login_at?: string | null }
export interface TokenResponse { user: User; access_token: string; refresh_token: string }

export type ProjectStatus = 'draft' | 'in_progress' | 'completed' | 'archived'
export interface Project { id: string; name: string; idea: string; description: string; project_type: string; domain: string; target_users: string; status: ProjectStatus; created_at: string; updated_at: string; progress: number }
export interface ProjectInput { name: string; idea: string; description?: string; project_type?: string; domain?: string; target_users?: string; status?: ProjectStatus }
export interface ProjectSummary { steps: Record<string, boolean>; percent: number; requirements_total: number; requirements_approved: number }
export interface Dashboard {
  total_projects: number
  status_counts: Record<string, number>
  recent_projects: Project[]
  requirements: { total: number; approved: number; completion_percent: number }
  average_progress: number
  recent_activity: { id: string; kind: string; message: string; project_id: string; project_name: string; created_at: string }[]
}

export interface Conversation { id: string; project_id: string; title: string; created_at: string; updated_at: string }
export interface ChatMessage { id: string; conversation_id: string; role: 'user' | 'assistant'; content: string; created_at: string; meta: Record<string, unknown> }
export interface Decision { id: string; project_id: string; text: string; source_message_id: string | null; created_at: string }

export interface Requirement {
  id: string; project_id: string; req_id: string; kind: 'functional' | 'non_functional'; title: string; description: string; actor: string
  priority: Priority; category: string; acceptance_criteria: string[]; depends_on: string[]; status: ReqStatus; source: 'ai' | 'manual'; created_at: string; updated_at: string
}
export interface Analysis {
  project_overview: string; actors: { name: string; description: string }[]; business_rules: string[]; assumptions: string[]; constraints: string[]
  dependencies: string[]; missing_requirements: string[]; potential_conflicts: string[]; ambiguities: string[]
}
export interface RequirementsResponse { analysis: Analysis | null; functional: Requirement[]; non_functional: Requirement[]; stale: boolean }
export interface RequirementChange { id: string; req_id: string; action: string; summary: string; created_at: string }
export interface RefineResult { req_id: string; current: Partial<Requirement>; proposal: Partial<Requirement>; status_warning: string }
export interface Clarification { id: string; question: string; reason: string; suggested_answers: string[]; answer: string; status: 'open' | 'answered' | 'skipped'; created_at: string; answered_at: string | null }

export interface Artifact<T> { type: string; data: T | null; version: number; stale: boolean; updated_at: string | null }
export interface TechChoice { category: string; technology: string; reason: string; advantages: string[]; disadvantages: string[] }
export interface TechStack { summary: string; choices: TechChoice[]; considerations: { factor: string; note: string }[] }
export interface PlanningInput {
  currency: string
  total_budget: number
  timeline_weeks: number
  team_size: number
  hourly_rate: number
  expected_users: string
  delivery_stage: string
  platforms: string[]
  must_have_features: string[]
  later_features: string[]
  integrations: string[]
  compliance_needs: string[]
  notes: string
}
export interface DeliveryPlan {
  inputs: PlanningInput
  feasibility: string
  executive_summary: string
  delivery_strategy: string
  architecture_recommendation: string
  architecture_reason: string
  budget: { stated_budget: number; estimated_low: number; estimated_high: number; monthly_running_low: number; monthly_running_high: number; budget_gap: number; note: string }
  timeline: { target_weeks: number; estimated_low_weeks: number; estimated_high_weeks: number; buffer_weeks: number; on_track: boolean; note: string }
  features: { feature: string; requirement_ids: string[]; phase: string; effort_hours: number; cost_estimate: number; rationale: string }[]
  milestones: { name: string; duration_weeks: number; outcome: string }[]
  team: { role: string; allocation: string; reason: string }[]
  build_vs_buy: string[]
  risks: { risk: string; impact: string; mitigation: string }[]
  next_steps: string[]
}
export interface Architecture {
  style: string; summary: string
  components: { id: string; name: string; type: string; responsibility: string; technologies: string[] }[]
  connections: { source: string; target: string; protocol: string; description: string }[]
  data_flows: { name: string; steps: string[] }[]
  deployment_description: string
  deployment_nodes: { name: string; description: string; components: string[] }[]
}
export interface DbField { name: string; type: string; required: boolean; primary_key: boolean; unique: boolean; description: string }
export interface Entity { name: string; description: string; requirement_ids: string[]; fields: DbField[]; indexes: { fields: string[]; unique: boolean; reason: string }[]; constraints: string[] }
export interface DatabaseDesign { database_type: string; entities: Entity[]; relationships: { from_entity: string; to_entity: string; type: string; description: string; via_field: string }[] }
export interface ApiField { name: string; type: string; required: boolean; description: string; location: string }
export interface Endpoint {
  id: string; method: string; path: string; summary: string; description: string; auth_required: boolean; requirement_ids: string[]; entities: string[]
  request_params: ApiField[]; request_body: ApiField[]; response_fields: ApiField[]; success_status: number; validation_rules: string[]; error_responses: { status: number; description: string }[]
}
export interface ApiDesign { title: string; version: string; base_path: string; auth_scheme: string; endpoints: Endpoint[] }
export interface BehaviorModel {
  name: string; initial_state: string
  states: { name: string; description: string; is_final: boolean }[]
  events: { name: string; description: string }[]
  transitions: { id: string; from_state: string; event: string; condition: string; action: string; to_state: string; requirement_ids: string[] }[]
}
export interface TestCase { id: string; requirement_id: string; scenario: string; preconditions: string[]; steps: string[]; expected_results: string[]; priority: Priority; test_type: string }
export interface TestCases { test_cases: TestCase[] }
export interface TraceLink { requirement_id: string; kind: 'behavior' | 'api' | 'database' | 'test'; target: string; source: string }
export interface TraceMatrix {
  rows: { req_id: string; title: string; kind: string; status: string; behaviors: string[]; apis: string[]; entities: string[]; tests: string[]; missing: string[] }[]
  coverage: { behavior: number; api: number; database: number; test: number; overall: number }
  missing: { req_id: string; title: string; missing: string[] }[]
  orphans: Record<string, string[]>
}
export interface Impact { requirement: string; dependent_requirements: string[]; behaviors: string[]; apis: string[]; entities: string[]; tests: string[] }

export type JobStatus = 'queued' | 'running' | 'succeeded' | 'failed'
export interface Job { id: string; project_id: string; task: string; status: JobStatus; progress: number; message: string; error: string | null; metrics: Record<string, unknown>; created_at: string; finished_at: string | null }
export interface GenerateOptions { overwrite_approved?: boolean; use_clarifications?: boolean; planning_input?: PlanningInput }
export interface VersionMeta { id: string; project_id: string; type: string; version: number; source: string; note: string; created_at: string }
export interface VersionChange { path: string; op: 'added' | 'removed' | 'changed'; before: unknown; after: unknown }
export interface VersionCompare { from: string; to: string; type: string; changes: VersionChange[]; affected: string[] }
export interface DocMeta { id: string; project_id: string; doc_type: string; title: string; created_at: string }
export interface DocFull extends DocMeta { markdown: string }

export interface TicketMessage { id: string; author_id: string; author_name: string; is_staff: boolean; content: string; created_at: string }
export interface Ticket { id: string; user_id: string; user_name: string; subject: string; description: string; category: string; status: 'open' | 'in_progress' | 'resolved' | 'closed'; messages: TicketMessage[]; created_at: string; updated_at: string }

export interface AdminStats { users: number; active_users: number; admins: number; projects: number; open_tickets: number; ai_requests: number; ai_failures: number; avg_latency_s: number | null; errors_logged: number; running_jobs: number }
export interface AdminProject { id: string; name: string; status: string; project_type: string; owner_email: string; progress: number; created_at: string; updated_at: string }
export interface AiUsageRow { id: string; task: string; provider: string; model: string; latency_s: number; prompt_tokens: number; completion_tokens: number; tokens_per_s: number | null; success: boolean; error: string | null; rss_mb: number | null; created_at: string }
export interface AiUsage { summary: { task: string; requests: number; failures: number; avg_latency_s: number; completion_tokens: number }[]; recent: AiUsageRow[] }
export interface AiHealth { provider: string; model: string; loaded: boolean; device: string | null; dtype?: string | null; error: string | null; load_seconds?: number | null; process_rss_mb?: number; system_available_mb?: number; mps_allocated_mb?: number }
export interface ErrorLog { id: string; where: string; error: string; details: string; created_at: string }
export interface PlatformSettings { registration_enabled: boolean; max_projects_per_user: number; ai_max_new_tokens_json: number; ai_temperature_json: number; ai_max_new_tokens_chat: number; ai_temperature_chat: number }
