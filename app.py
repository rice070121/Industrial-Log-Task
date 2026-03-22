from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import os
import re
from dotenv import load_dotenv
from core.api_client import call_api as _call_api

load_dotenv()
app = Flask(__name__)
CORS(app)

# --- RAG: 知识库加载与检索 ---

def load_knowledge_base():
    kb_path = os.path.join(os.path.dirname(__file__), 'data', 'knowledge_base.json')
    try:
        with open(kb_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data.get('knowledge_base', [])
    except Exception:
        return []

KNOWLEDGE_BASE = load_knowledge_base()

def search_knowledge_base(log_text):
    matches = []
    text_lower = log_text.lower()

    codes = re.findall(r'((?:ERR|WARN|INFO)_\d+)', log_text, re.IGNORECASE)

    for entry in KNOWLEDGE_BASE:
        matched = False
        for code in codes:
            if code.upper() == entry['error_code'].upper():
                matched = True
                break
        if not matched:
            for kw in entry['keywords']:
                if kw.lower() in text_lower:
                    matched = True
                    break
        if matched:
            matches.append(entry)

    return matches

def is_log_input(text: str) -> bool:
    """判断输入是否为工业日志（而非普通对话）。"""
    log_patterns = [
        r'(ERR|WARN|INFO|FAULT|ALARM)_\d+',
        r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}',
        r'\[(?:ERROR|WARNING|INFO|DEBUG|CRITICAL)\]',
        r'axis\s*\d+|spindle|coolant|servo|encoder|plc|cnc',
        r'temperature:\s*\d+|pressure:\s*\d+|voltage:\s*\d+',
        r'^\s*\d+\.\d+\s+[A-Z]{2,}',
    ]
    for pattern in log_patterns:
        if re.search(pattern, text, re.IGNORECASE | re.MULTILINE):
            return True
    # 纯英文且含冒号/数字组合，也视为日志
    if re.search(r'[A-Z_]{3,}\s*[:=]\s*[\d.]+', text):
        return True
    return False

# --- API 调用 ---

def call_api(messages):
    return _call_api(messages)

# --- 路由 ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """双模式聊天接口：自动识别日志分析 or 普通对话。"""
    try:
        body = request.json
        user_input: str = body.get('message', '').strip()
        history: list = body.get('history', [])   # [{role, content}, ...]

        if not user_input:
            return jsonify({'success': False, 'error': '消息不能为空'}), 400

        # --- 模式判断 ---
        log_mode = is_log_input(user_input)
        kb_matches = search_knowledge_base(user_input) if log_mode else []

        # --- 构建 System Prompt ---
        if log_mode:
            system_prompt = (
                "你是一个名为 Industrial-Bot 的专业工业机床智能运维助手。\n"
                "当用户输入机床传感器日志或故障代码时，你需要：\n"
                "1. 将日志内容翻译并解释为中文；\n"
                "2. 分析故障根因，判断严重等级（严重 / 警告 / 提示）；\n"
                "3. 给出具体的处理建议和操作步骤；\n"
                "4. 如有知识库匹配结果，优先采用。\n"
                "回复请使用清晰的结构化格式（标题 + 要点）。"
            )
            if kb_matches:
                solutions_text = "\n".join(
                    f"- {m['error_code']}（{m['phenomenon']}）：{m['solution']}"
                    for m in kb_matches
                )
                system_prompt += (
                    f"\n\n【知识库匹配结果】\n{solutions_text}\n"
                    "请在分析结果中针对每条错误码附上：「建议操作：[对应解决方案]」"
                )
        else:
            system_prompt = (
                "你是一个名为 Industrial-Bot 的全能智能助理，由 DeepSeek 驱动。\n"
                "你既是工业机床领域的运维专家，也是一个亲切、博学的生活助手。\n"
                "当用户提问非日志类问题时，请像朋友一样自然、友好地回答，"
                "涵盖技术、生活、学习等各类话题，回复简洁明了，必要时可适当展开。"
            )

        # --- 构建消息列表（含历史上下文）---
        messages = [{"role": "system", "content": system_prompt}]
        for msg in history[-20:]:   # 最多保留最近 20 条历史
            if msg.get('role') in ('user', 'assistant') and msg.get('content'):
                messages.append({"role": msg['role'], "content": msg['content']})
        messages.append({"role": "user", "content": user_input})

        result = call_api(messages)
        reply = result['choices'][0]['message']['content']

        return jsonify({
            'success': True,
            'reply': reply,
            'mode': 'log' if log_mode else 'chat',
            'kb_matches': len(kb_matches)
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# 保留旧接口以兼容（直接转发到新接口逻辑）
@app.route('/translate', methods=['POST'])
def translate():
    try:
        data = request.json
        logs = data.get('logs', '')
        kb_matches = search_knowledge_base(logs)
        system_prompt = (
            "你是一个专业工业机床日志分析助手。请将日志翻译成中文，"
            "分析故障根因并给出处理建议。"
        )
        if kb_matches:
            solutions_text = "\n".join(
                f"- {m['error_code']}（{m['phenomenon']}）：{m['solution']}"
                for m in kb_matches
            )
            system_prompt += (
                f"\n\n【知识库匹配】\n{solutions_text}\n"
                "请针对每条错误码附上：「建议操作：[对应解决方案]」"
            )
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": logs}
        ]
        result = call_api(messages)
        return jsonify({
            'success': True,
            'translation': result['choices'][0]['message']['content'],
            'kb_matches': len(kb_matches)
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
