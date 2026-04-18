"""消息拼装：构建发给 LLM 的完整消息列表。"""

from app.tools.registry import get_tools_definitions


def _build_skill_prompt(skills: list[dict]) -> str:
    """根据技能列表生成技能提示文本。

    Args:
        skills: 角色技能列表 [{"name": "观星", "id": "weather", "desc": "预测天气"}]。
    """
    skill_ids = [s["id"] for s in skills]
    definitions = get_tools_definitions(skill_ids)
    if not definitions:
        return ""

    # 构建 id → tool definition 映射
    tool_map = {t["function"]["name"]: t["function"]["description"] for t in definitions}

    lines = ["你拥有以下技能，可以在对话中使用："]
    for skill in skills:
        sid = skill["id"]
        display_name = skill.get("name", sid)
        display_desc = skill.get("desc", "")
        tool_desc = tool_map.get(sid, "")
        lines.append(f"- {display_name}：{display_desc}。{tool_desc}")
    lines.append("使用技能时，请用角色语气自然地将结果融入对话中，不要提及\"工具\"或\"API\"。")
    return "\n".join(lines)


def build_messages(
    system_prompt: str,
    history: list[dict],
    user_message: str,
    max_history: int = 20,
    skills: list[dict] | None = None,
) -> list[dict]:
    """拼装发给 LLM 的完整消息列表。

    Args:
        system_prompt: 系统提示词（角色人设）。
        history: 历史对话 [{"role": "user/assistant", "content": "..."}]。
        user_message: 当前用户消息。
        max_history: 保留的最近历史消息条数。
        skills: 角色技能列表 [{"name": "观星", "id": "weather", "desc": "预测天气"}]。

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
