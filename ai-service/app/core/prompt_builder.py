"""消息拼装：构建发给 LLM 的完整消息列表。"""

from app.tools.registry import get_tools_definitions


def _build_skill_prompt(skill_ids: list[str]) -> str:
    """根据技能 ID 列表生成技能提示文本。"""
    definitions = get_tools_definitions(skill_ids)
    if not definitions:
        return ""

    lines = ["你拥有以下技能，可以在对话中使用："]
    for tool_def in definitions:
        func = tool_def["function"]
        lines.append(f"- {func['name']}：{func['description']}")
    lines.append("使用技能时，请用角色语气自然地将结果融入对话中，不要提及\"工具\"或\"API\"。")
    return "\n".join(lines)


def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
    skills: list[str] | None = None,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表。

    Args:
        system_prompt: 系统提示词（角色人设）。
        history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
        user_message: 当前用户消息。
        max_history: 保留的最近历史消息条数。
        skills: 角色技能 ID 列表，如 ["weather", "news"]。

    Returns:
        完整的 messages 列表，可直接传给 LLM API。
    """
    prompt = system_prompt
    if skills:
        skill_prompt = _build_skill_prompt(skills)
        if skill_prompt:
            prompt = f"{system_prompt}\n\n{skill_prompt}"

    truncated = history[-max_history:]
    messages = [{"role": "system", "content": prompt}]
    messages.extend(truncated)
    messages.append({"role": "user", "content": user_message})
    return messages
