from app.ai import prompt_service as ps
from app.ai.ai_types import TaskContext


def build_messages(ctx: TaskContext, history: list[dict], user_message: str) -> list[dict]:
    return ps.chat_messages(ctx, history, user_message)
