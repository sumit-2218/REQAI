"""Document shapes stored in MongoDB (documentation only; validation lives in app.schemas).

users:               id, name, email, password_hash, role(user|admin), is_active, organization, bio, last_login_at
projects:            id, owner_id, name, idea, description, project_type, domain, target_users, status
conversations:       id, project_id, title            messages: id, conversation_id, project_id, role, content, meta
decisions:           id, project_id, text, source_message_id
requirements:        id, project_id, req_id(FR-001|NFR-001), kind, title, description, actor, priority, category,
                     acceptance_criteria[], depends_on[], status(draft|approved|rejected), source(ai|manual)
requirement_changes: id, project_id, req_id, action, summary, before, after
clarifications:      id, project_id, question, reason, suggested_answers[], answer, status, answered_at
artifacts:           id, project_id, owner_id, type, data, version, stale     (one document per project + type)
artifact_versions:   id, project_id, type, version, data, source(ai|user|restore|duplicate), note
documents:           id, project_id, doc_type, title, markdown, payload
jobs:                id, project_id, owner_id, task, status, progress, message, error, metrics
support_tickets:     id, user_id, user_name, subject, description, category, status, messages[]
ai_usage / activity / error_logs / refresh_tokens / password_resets / settings
"""
