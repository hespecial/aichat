def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表。

    Args:
        system_prompt: 系统提示词（角色人设）。
        history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
        user_message: 当前用户消息。
        max_history: 保留的最近历史消息条数。

    Returns:
        完整的 messages 列表，可直接传给 LLM API。
    """
    truncated = history[-max_history:]
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(truncated)
    messages.append({"role": "user", "content": user_message})
    return messages
