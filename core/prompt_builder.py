import re

LANGUAGES = {
    "简体中文": "简体中文",
    "繁體中文": "繁體中文",
    "English": "English",
    "日本語": "日本語",
    "한국어": "한국어",
    "Deutsch": "Deutsch",
    "Français": "Français",
    "Español": "Español",
}

SYSTEM_PROMPT_BASE = (
    "你是一个名为 Industrial-Bot 的智能运维助手。"
    "你的任务是提取日志机器码、分析故障根因，并基于专家案例给出诊断方案。"
)


def parse_command(user_input):
    """解析用户指令，返回 (command, content, extra)。
    支持:
      Learn: ERR_001 -> 解决方案  → ("learn", "ERR_001", "解决方案")
      Analyze: [日志]            → ("analyze", 日志内容, None)
      Search: [关键词]           → ("search", 关键词, None)
      其他                       → ("chat", 原文, None)
    """
    m = re.match(r"^(?:Learn|learn|学习)[:\s：]\s*(\S+)\s*[-=>\->]+\s*(.+)", user_input, re.DOTALL)
    if m:
        return "learn", m.group(1).strip(), m.group(2).strip()

    m = re.match(r"^(?:Analyze|analyze|解析)[:\s：]\s*(.+)", user_input, re.DOTALL)
    if m:
        return "analyze", m.group(1).strip(), None

    m = re.match(r"^(?:Search|search|搜索|检索)[:\s：]\s*(.+)", user_input, re.DOTALL)
    if m:
        return "search", m.group(1).strip(), None

    return "chat", user_input.strip(), None


def build_messages(chat_history, kb_matches=None, case_matches=None, target_lang="简体中文", expert_solutions=None):
    """基于完整对话历史构建 messages 列表。"""
    system_prompt = SYSTEM_PROMPT_BASE
    system_prompt += f"\n请使用{target_lang}回复。"

    if expert_solutions:
        expert_text = "\n".join(
            f"- {code}：{sol}" for code, sol in expert_solutions.items()
        )
        system_prompt += (
            f"\n\n以下是专家定义方案（优先级最高，请优先采用）：\n{expert_text}"
        )

    if kb_matches:
        solutions_text = "\n".join(
            f"- {m['error_code']}（{m['phenomenon']}）：{m['solution']}"
            for m in kb_matches
        )
        system_prompt += (
            f"\n\n以下是从本地知识库中检索到的相关解决方案：\n{solutions_text}\n\n"
            "请在回复中针对每条匹配的错误码附上：\n「建议操作：[对应的解决方案]」"
        )

    if case_matches:
        cases_text = "\n".join(
            f"- 问题：{c['problem']}\n  解决方法：{c['solution']}"
            for c in case_matches
        )
        system_prompt += (
            f"\n\n以下是工程师上传的历史案例中检索到的相关解决方法：\n{cases_text}\n\n"
            "请结合这些案例，给出具体的「解决方案」建议。"
        )

    messages = [{"role": "system", "content": system_prompt}]
    # 排除最后一条（调用方已将当前用户消息 append 到 chat_history，
    # 但 API 调用时不应重复发送，由调用方在 messages 末尾单独追加）
    history_to_send = chat_history[:-1] if chat_history and chat_history[-1]["role"] == "user" else chat_history
    for msg in history_to_send:
        messages.append({"role": msg["role"], "content": msg["content"]})

    # 追加最新用户消息
    if chat_history and chat_history[-1]["role"] == "user":
        messages.append({"role": "user", "content": chat_history[-1]["content"]})

    return messages
