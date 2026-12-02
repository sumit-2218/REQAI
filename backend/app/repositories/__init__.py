from app.repositories.base import Repository, new_id, utcnow


class Users(Repository):
    name = "users"

    async def by_email(self, email: str):
        return await self.one({"email": email.lower()})


class Projects(Repository):
    name = "projects"


class Conversations(Repository):
    name = "conversations"


class Messages(Repository):
    name = "messages"


class Decisions(Repository):
    name = "decisions"


class Requirements(Repository):
    name = "requirements"


class RequirementChanges(Repository):
    name = "requirement_changes"


class Clarifications(Repository):
    name = "clarifications"


class Artifacts(Repository):
    name = "artifacts"

    async def by_type(self, project_id: str, type_: str):
        return await self.one({"project_id": project_id, "type": type_})


class ArtifactVersions(Repository):
    name = "artifact_versions"


class Documents(Repository):
    name = "documents"


class Jobs(Repository):
    name = "jobs"


class Tickets(Repository):
    name = "support_tickets"


class AiUsage(Repository):
    name = "ai_usage"


class Activity(Repository):
    name = "activity"


class ErrorLogs(Repository):
    name = "error_logs"


class RefreshTokens(Repository):
    name = "refresh_tokens"


class PasswordResets(Repository):
    name = "password_resets"


class PlatformSettings(Repository):
    name = "settings"

    async def get_all(self) -> dict:
        doc = await self.get("platform") or {}
        return {k: v for k, v in doc.items() if k not in ("_id", "id", "created_at", "updated_at")}

    async def save(self, values: dict) -> None:
        if await self.get("platform"):
            await self.update("platform", values)
        else:
            await self.insert({"id": "platform", **values})


# every collection that stores per-project content (used for cascade delete)
PROJECT_COLLECTIONS = ["conversations", "messages", "decisions", "requirements", "requirement_changes", "clarifications", "artifacts", "artifact_versions", "documents", "jobs", "activity"]

__all__ = ["new_id", "utcnow", "PROJECT_COLLECTIONS"]
