import streamlit as st
import os
import sys
import csv
import io
import re as _re
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.vector_store import search, init_collection, add_cases, search_cases, get_all, get_all_cases
from core.api_client import call_api
from core.prompt_builder import build_messages, parse_command, LANGUAGES
from core.solutions_db import init_db, get_solution, upsert_solution, get_all_solutions, add_favorite, get_all_favorites

st.set_page_config(page_title="Industrial-Bot 智能运维监控台", layout="wide", page_icon="⚙️")

# ===================== 主题样式 =====================
THEMES = {
    "🌊 深海蓝": """
        :root { --ind-primary: #0d47a1; --ind-accent: #00e5ff; --ind-border: #1e3a5f; }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0a1929 0%, #0d2137 100%) !important; }
        [data-testid="stMetric"] { background: linear-gradient(135deg, #102a43, #1a3a5c); border: 1px solid #1e3a5f; }
        [data-testid="stMetric"] label { color: #90caf9 !important; }
        .ind-header { background: linear-gradient(90deg, #0d47a1, #1565c0, #0d47a1); }
        .ind-header p { color:#90caf9; }
        .ind-card { background: linear-gradient(135deg, #102a43, #1a3a5c); border: 1px solid #1e3a5f; color: #cfd8dc; }
        .ind-card h4 { color:#90caf9; }
    """,
    "🌙 暗夜黑": """
        :root { --ind-primary: #1a1a1a; --ind-accent: #00ff88; --ind-border: #333; }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0a0a0a 0%, #1a1a1a 100%) !important; }
        [data-testid="stMetric"] { background: linear-gradient(135deg, #1a1a1a, #2a2a2a); border: 1px solid #333; }
        [data-testid="stMetric"] label { color: #00ff88 !important; }
        .ind-header { background: linear-gradient(90deg, #1a1a1a, #2a2a2a, #1a1a1a); }
        .ind-header p { color:#00ff88; }
        .ind-card { background: linear-gradient(135deg, #1a1a1a, #2a2a2a); border: 1px solid #333; color: #e0e0e0; }
        .ind-card h4 { color:#00ff88; }
    """,
    "🔥 工业红": """
        :root { --ind-primary: #b71c1c; --ind-accent: #ff6f00; --ind-border: #5d0f0f; }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #1a0505 0%, #2d0a0a 100%) !important; }
        [data-testid="stMetric"] { background: linear-gradient(135deg, #3d1010, #5d1515); border: 1px solid #5d0f0f; }
        [data-testid="stMetric"] label { color: #ff8a80 !important; }
        .ind-header { background: linear-gradient(90deg, #b71c1c, #d32f2f, #b71c1c); }
        .ind-header p { color:#ff8a80; }
        .ind-card { background: linear-gradient(135deg, #3d1010, #5d1515); border: 1px solid #5d0f0f; color: #ffcdd2; }
        .ind-card h4 { color:#ff8a80; }
    """,
    "💚 科技绿": """
        :root { --ind-primary: #1b5e20; --ind-accent: #76ff03; --ind-border: #2e7d32; }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #0a1f0a 0%, #1b3a1b 100%) !important; }
        [data-testid="stMetric"] { background: linear-gradient(135deg, #1b3a1b, #2d5a2d); border: 1px solid #2e7d32; }
        [data-testid="stMetric"] label { color: #a5d6a7 !important; }
        .ind-header { background: linear-gradient(90deg, #1b5e20, #2e7d32, #1b5e20); }
        .ind-header p { color:#a5d6a7; }
        .ind-card { background: linear-gradient(135deg, #1b3a1b, #2d5a2d); border: 1px solid #2e7d32; color: #c8e6c9; }
        .ind-card h4 { color:#a5d6a7; }
    """,
    "🟣 紫罗兰": """
        :root { --ind-primary: #4a148c; --ind-accent: #e040fb; --ind-border: #6a1b9a; }
        section[data-testid="stSidebar"] { background: linear-gradient(180deg, #1a0a2e 0%, #2d1b4e 100%) !important; }
        [data-testid="stMetric"] { background: linear-gradient(135deg, #2d1b4e, #4a2d6e); border: 1px solid #6a1b9a; }
        [data-testid="stMetric"] label { color: #ce93d8 !important; }
        .ind-header { background: linear-gradient(90deg, #4a148c, #6a1b9a, #4a148c); }
        .ind-header p { color:#ce93d8; }
        .ind-card { background: linear-gradient(135deg, #2d1b4e, #4a2d6e); border: 1px solid #6a1b9a; color: #e1bee7; }
        .ind-card h4 { color:#ce93d8; }
    """
}

if "theme" not in st.session_state:
    st.session_state.theme = "🌊 深海蓝"

# ===================== 全局 CSS =====================
st.markdown(f"""
<style>
{THEMES[st.session_state.theme]}
#MainMenu {{ visibility: hidden; }}
header[data-testid="stHeader"] .stDeployButton {{ display: none !important; }}
footer {{ visibility: hidden; }}
section[data-testid="stSidebar"] * {{ color: #cfd8dc !important; }}
section[data-testid="stSidebar"] hr {{ border-color: var(--ind-border) !important; }}
[data-testid="stMetric"] {{ border-radius: 10px; padding: 16px 20px; box-shadow: 0 2px 12px rgba(0,0,0,.3); }}
[data-testid="stMetric"] [data-testid="stMetricValue"] {{ color: #e0e0e0 !important; font-weight: 800 !important; }}
.ind-status-bar {{ display:flex; gap:10px; margin:12px 0 20px; flex-wrap:wrap; }}
.ind-status-chip {{ padding:10px 20px; border-radius:8px; font-weight:700; font-size:.95rem; color:#fff; box-shadow:0 2px 8px rgba(0,0,0,.25); min-width:140px; text-align:center; }}
.ind-chip-red {{ background:linear-gradient(135deg,#e53935,#b71c1c); }}
.ind-chip-yellow {{ background:linear-gradient(135deg,#fdd835,#f9a825); color:#333!important; }}
.ind-chip-green {{ background:linear-gradient(135deg,#43a047,#1b5e20); }}
.ind-chip-grey {{ background:linear-gradient(135deg,#546e7a,#37474f); }}
.ind-header {{ padding: 18px 28px; border-radius: 12px; margin-bottom: 20px; box-shadow: 0 4px 16px rgba(0,0,0,.3); }}
.ind-header h2 {{ margin:0; color:#fff; font-size:1.5rem; }}
.ind-header p {{ margin:4px 0 0; font-size:.88rem; }}
.ind-card {{ border-radius: 10px; padding: 18px 22px; margin-bottom: 14px; box-shadow: 0 2px 10px rgba(0,0,0,.2); }}
.ind-card h4 {{ margin:0 0 8px; }}
.ind-card p {{ margin:4px 0; font-size:.92rem; }}
</style>
""", unsafe_allow_html=True)

# ===================== 初始化 =====================
@st.cache_resource
def get_chroma_client():
    import chromadb
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return chromadb.PersistentClient(path=os.path.join(base_dir, "data", "chroma_db"))

client = get_chroma_client()
init_collection(client)
init_db()

@st.cache_data(ttl=30)
def _cached_get_all_solutions():
    return get_all_solutions()

@st.cache_data(ttl=30)
def _cached_get_all_cases(_client):
    return get_all_cases(_client)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "last_log" not in st.session_state:
    st.session_state.last_log = None
if "last_statuses" not in st.session_state:
    st.session_state.last_statuses = []

# ===================== 辅助函数 =====================
def _extract_statuses(log_text):
    pairs = []
    for line in log_text.splitlines():
        code_m = _re.search(r"(ERR_\d+)", line, _re.IGNORECASE)
        stat_m = _re.search(r"\[STAT:\s*(RED|YELLOW|GREEN)\]", line, _re.IGNORECASE)
        if code_m and stat_m:
            pairs.append((code_m.group(1).upper(), stat_m.group(1).upper()))
    return pairs

def _render_status_bar(statuses):
    if not statuses:
        st.markdown('<div class="ind-status-bar"><div class="ind-status-chip ind-chip-grey">⚪ 暂无日志状态</div></div>', unsafe_allow_html=True)
        return
    chips = ""
    for code, stat in statuses:
        css = {"RED":"ind-chip-red","YELLOW":"ind-chip-yellow","GREEN":"ind-chip-green"}.get(stat,"ind-chip-grey")
        icon = {"RED":"🔴","YELLOW":"🟡","GREEN":"🟢"}.get(stat,"⚪")
        chips += f'<div class="ind-status-chip {css}">{icon} {code}</div>'
    st.markdown(f'<div class="ind-status-bar">{chips}</div>', unsafe_allow_html=True)

def _generate_report():
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = ["# 工业事故排查报告", f"**生成时间：** {now}\n"]
    if st.session_state.last_statuses:
        lines += ["## 设备状态摘要\n", "| 故障码 | 状态 |", "|--------|------|"]
        for code, stat in st.session_state.last_statuses:
            lines.append(f"| {code} | {stat} |")
        lines.append("")
    lines.append("## 诊断过程\n")
    for msg in st.session_state.chat_history:
        role = "🔧 工程师" if msg["role"] == "user" else "🤖 系统分析"
        lines += [f"### {role}\n", msg["content"] + "\n"]
        if msg.get("kb_matches"):
            lines.append("**知识库匹配：**\n")
            for m in msg["kb_matches"]:
                lines.append(f"- {m['error_code']}（{m['phenomenon']}）：{m['solution']}")
            lines.append("")
        if msg.get("case_matches"):
            lines.append("**案例库匹配：**\n")
            for c in msg["case_matches"]:
                lines.append(f"- {c['problem']}：{c['solution']}")
            lines.append("")
    lines.append("---\n*报告由 Industrial-Bot 自动生成*")
    return "\n".join(lines)

# ===================== 侧边栏 =====================
with st.sidebar:
    st.markdown("## ⚙️ Industrial-Bot")
    st.caption("智能运维监控台 v2.0")

    # 主题选择
    st.divider()
    selected_theme = st.selectbox("🎨 界面风格", list(THEMES.keys()), index=list(THEMES.keys()).index(st.session_state.theme))
    if selected_theme != st.session_state.theme:
        st.session_state.theme = selected_theme
        st.rerun()

    # 数据快照 metrics
    st.divider()
    all_solutions = _cached_get_all_solutions()
    all_cases = _cached_get_all_cases(client)
    red_count = sum(1 for _, s in st.session_state.last_statuses if s == "RED")
    m1, m2, m3 = st.columns(3)
    m1.metric("已解决故障", len(all_solutions))
    m2.metric("待审核案例", len(all_cases))
    m3.metric("高危告警", red_count)

    st.divider()
    page = st.radio("功能导航", [
        "💬 智能诊断",
        "📜 历史溯源",
        "⭐ 专家收藏",
        "💡 运维指南",
    ], label_visibility="collapsed")

    st.divider()
    target_lang = st.selectbox("目标语言", list(LANGUAGES.keys()), index=0)

    # 导出 & 清空
    st.divider()
    c1, c2 = st.columns(2)
    with c1:
        if st.session_state.chat_history:
            st.download_button("📄 导出报告", data=_generate_report(),
                               file_name=f"排查报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                               mime="text/markdown")
    with c2:
        if st.button("🗑️ 清空对话"):
            st.session_state.chat_history = []
            st.session_state.last_log = None
            st.session_state.last_statuses = []
            st.rerun()

# ===================== 页面头部 =====================
now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
st.markdown(f'<div class="ind-header"><h2>{page}</h2><p>🕐 {now_str}</p></div>', unsafe_allow_html=True)

# 状态指示灯（所有页面可见）
_render_status_bar(st.session_state.last_statuses)

# 顶部 metrics 概览
mc1, mc2, mc3, mc4 = st.columns(4)
mc1.metric("今日处理数", len(st.session_state.chat_history) // 2)
mc2.metric("高危告警", red_count, delta=None)
mc3.metric("专家方案数", len(all_solutions))
mc4.metric("案例库总量", len(all_cases))

# ===================== 💬 智能诊断 =====================
if page == "💬 智能诊断":
    st.markdown("---")

    # 指令说明
    with st.expander("📋 指令说明"):
        st.markdown(
            "- `Analyze: [日志]` — 解析日志并诊断\n"
            "- `Search: [关键词]` — 检索知识库\n"
            "- `Learn: [故障码] -> [解决方案]` — 学习专家方案\n"
            "- 直接输入 — 自由对话（支持上下文）"
        )

    # 加载示例
    col1, col2 = st.columns([3, 1])
    with col1:
        sample_files = ["raw_logs.txt", "sample_log_1.txt", "sample_log_2.txt", "sample_log_3.txt", "sample_log_4.txt"]
        selected_sample = st.selectbox("选择示例", sample_files, label_visibility="collapsed")
    with col2:
        def _load_sample():
            sample_path = os.path.join(os.path.dirname(__file__), "data", selected_sample)
            if os.path.exists(sample_path):
                with open(sample_path, "r", encoding="utf-8") as f:
                    st.session_state._prefill = f"Analyze: {f.read()}"
        st.button("📂 加载", on_click=_load_sample)

    # 渲染历史消息
    for idx, msg in enumerate(st.session_state.chat_history):
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("kb_matches"):
                with st.expander("知识库匹配"):
                    for m in msg["kb_matches"]:
                        severity = m.get("severity", "")
                        scolor = {"RED":"error","YELLOW":"running","GREEN":"complete"}.get(severity, "complete")
                        with st.status(f"{m['error_code']} — {m['phenomenon']}", state=scolor):
                            st.markdown(f"解决方案：{m['solution']}")
            if msg.get("case_matches"):
                with st.expander("案例库匹配"):
                    for c in msg["case_matches"]:
                        st.markdown(f"📋 **{c['problem'][:60]}**\n\n解决方法：{c['solution']}")
            # 反馈按钮
            if msg["role"] == "assistant" and msg.get("error_codes"):
                cols = st.columns([1, 1, 1, 5])
                with cols[0]:
                    if st.button("✅ 采纳", key=f"adopt_{idx}"):
                        for code in msg["error_codes"]:
                            upsert_solution(code, msg["content"])
                        st.success("已将当前回复存为专家方案")
                with cols[1]:
                    if st.button("✏️ 纠错", key=f"correct_{idx}"):
                        st.session_state[f"show_correct_{idx}"] = True
                with cols[2]:
                    if st.button("⭐ 收藏", key=f"fav_{idx}"):
                        error_code = msg["error_codes"][0] if msg["error_codes"] else ""
                        add_favorite(error_code, msg["content"])
                        st.success("已收藏该诊断结果")
                if st.session_state.get(f"show_correct_{idx}"):
                    new_sol = st.text_area("输入正确方案", key=f"correct_text_{idx}")
                    if st.button("提交纠错", key=f"submit_correct_{idx}"):
                        if new_sol.strip():
                            for code in msg["error_codes"]:
                                upsert_solution(code, new_sol.strip())
                            st.success("专家方案已更新")
                            st.session_state[f"show_correct_{idx}"] = False
            elif msg["role"] == "assistant":
                if st.button("⭐ 收藏", key=f"fav_{idx}"):
                    add_favorite("", msg["content"])
                    st.success("已收藏该诊断结果")

    # 聊天输入
    prefill = st.session_state.pop("_prefill", None)
    user_input = st.chat_input("输入指令或日志（Analyze: / Search: / Learn: / 自由对话）")
    if prefill and not user_input:
        user_input = prefill

    if user_input:
        st.session_state.chat_history.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        command, content, extra = parse_command(user_input)
        kb_matches = []
        case_matches = []
        expert_solutions = {}
        error_codes = []

        with st.chat_message("assistant"):
            if command == "learn":
                upsert_solution(content, extra)
                reply = f"✅ 已学习：**{content.upper()}** → {extra}"
                st.markdown(reply)
                st.session_state.chat_history.append({"role": "assistant", "content": reply})
                messages = None

            elif command == "analyze":
                st.session_state.last_log = content
                error_codes = _re.findall(r"ERR_\d+", content.upper())
                statuses = _extract_statuses(content)
                if statuses:
                    st.session_state.last_statuses = statuses
                for code in error_codes:
                    sol = get_solution(code)
                    if sol:
                        expert_solutions[code] = sol
                with st.spinner("🔍 正在检索工业知识库..."):
                    kb_matches = search(content, n=3, client=client)
                    case_matches = search_cases(content, n=3, client=client)
                messages = build_messages(
                    st.session_state.chat_history,
                    kb_matches=kb_matches, case_matches=case_matches,
                    target_lang=target_lang, expert_solutions=expert_solutions,
                )

            elif command == "search":
                with st.spinner("🔍 正在检索工业知识库..."):
                    kb_matches = search(content, n=5, client=client)
                    case_matches = search_cases(content, n=3, client=client)
                if kb_matches or case_matches:
                    messages = build_messages(
                        st.session_state.chat_history,
                        kb_matches=kb_matches, case_matches=case_matches,
                        target_lang=target_lang,
                    )
                else:
                    reply = f"未在知识库和案例库中找到与「{content}」相关的记录。"
                    st.markdown(reply)
                    st.session_state.chat_history.append({"role": "assistant", "content": reply})
                    messages = None

            else:
                context_keywords = ["刚才", "上一条", "之前", "那个问题", "怎么处理", "怎么解决"]
                if st.session_state.last_log and any(kw in content for kw in context_keywords):
                    with st.spinner("🔍 正在检索工业知识库..."):
                        kb_matches = search(st.session_state.last_log, n=3, client=client)
                        case_matches = search_cases(st.session_state.last_log, n=3, client=client)
                messages = build_messages(
                    st.session_state.chat_history,
                    kb_matches=kb_matches, case_matches=case_matches,
                    target_lang=target_lang,
                )

            # 调用 API
            if messages is not None:
                with st.spinner("🤖 AI 分析中，请稍候..."):
                    try:
                        response = call_api(messages)
                        reply = response["choices"][0]["message"]["content"]
                    except Exception as e:
                        reply = None
                        error_msg = f"调用失败：{e}"
                        st.error(error_msg)
                        st.session_state.chat_history.append({"role": "assistant", "content": error_msg})
                if reply is not None:
                    st.markdown(reply)
                    assistant_msg = {"role": "assistant", "content": reply}
                    if error_codes:
                        assistant_msg["error_codes"] = error_codes
                    if kb_matches:
                        assistant_msg["kb_matches"] = kb_matches
                        with st.expander("知识库匹配"):
                            for m in kb_matches:
                                severity = m.get("severity", "")
                                scolor = {"RED":"error","YELLOW":"running","GREEN":"complete"}.get(severity,"complete")
                                with st.status(f"{m['error_code']} — {m['phenomenon']}", state=scolor):
                                    st.markdown(f"解决方案：{m['solution']}")
                    if case_matches:
                        assistant_msg["case_matches"] = case_matches
                        with st.expander("案例库匹配"):
                            for c in case_matches:
                                st.markdown(f"📋 **{c['problem'][:60]}**\n\n解决方法：{c['solution']}")
                    st.session_state.chat_history.append(assistant_msg)

# ===================== 📜 历史溯源 =====================
elif page == "📜 历史溯源":
    st.markdown("---")
    all_kb = get_all(client)

    search_term = st.text_input("🔍 搜索故障码或关键词", placeholder="例如 ERR_001、温度、振动")
    severity_filter = st.multiselect("按严重等级筛选", ["RED", "YELLOW", "GREEN"], default=["RED", "YELLOW", "GREEN"])

    filtered = []
    for entry in all_kb:
        if entry.get("severity", "") not in severity_filter:
            continue
        if search_term:
            haystack = f"{entry.get('error_code','')} {entry.get('phenomenon','')} {entry.get('solution','')}".lower()
            if search_term.lower() not in haystack:
                continue
        filtered.append(entry)

    st.caption(f"共 {len(filtered)} 条记录")
    for entry in filtered:
        severity = entry.get("severity", "")
        scolor = {"RED": "error", "YELLOW": "running", "GREEN": "complete"}.get(severity, "complete")
        icon = {"RED": "🔴", "YELLOW": "🟡", "GREEN": "🟢"}.get(severity, "⚪")
        with st.status(f"{icon} {entry['error_code']} — {entry.get('phenomenon', '')}", state=scolor):
            st.markdown(f"**解决方案：** {entry.get('solution', '')}")
            if entry.get("keywords"):
                st.markdown(f"**关键词：** {entry['keywords']}")

# ===================== ⭐ 专家收藏 =====================
elif page == "⭐ 专家收藏":
    st.markdown("---")

    # 收藏记录
    favorites = get_all_favorites()
    st.subheader("⭐ 收藏记录")
    if not favorites:
        st.info("暂无收藏记录。在智能诊断页面点击「⭐ 收藏」按钮来收藏诊断结果。")
    else:
        st.caption(f"共 {len(favorites)} 条收藏")
        for fav in favorites:
            with st.container():
                code_label = f"🏷️ {fav['error_code']}" if fav["error_code"] else "🏷️ 通用"
                st.markdown(
                    f'<div class="ind-card">'
                    f'<h4>{code_label}</h4>'
                    f'<p>{fav["content"][:500]}</p>'
                    f'<p style="color:#78909c;font-size:.8rem;">收藏于 {fav["created_at"]}</p>'
                    f'</div>', unsafe_allow_html=True
                )

    st.markdown("---")
    st.subheader("📌 专家方案库")
    solutions = get_all_solutions()

    if not solutions:
        st.info("暂无专家方案。使用 `Learn:` 指令或在诊断后点击「采纳」来积累专家经验。")
    else:
        st.caption(f"共 {len(solutions)} 条已验证专家方案")
        for sol in solutions:
            with st.container():
                st.markdown(
                    f'<div class="ind-card">'
                    f'<h4>🏷️ {sol["error_code"]}</h4>'
                    f'<p>{sol["solution"]}</p>'
                    f'<p style="color:#78909c;font-size:.8rem;">更新于 {sol["updated_at"]}</p>'
                    f'</div>', unsafe_allow_html=True
                )

    # 手动添加
    st.markdown("---")
    st.subheader("手动添加专家方案")
    with st.form("add_solution_form"):
        new_code = st.text_input("故障码", placeholder="ERR_001")
        new_solution = st.text_area("解决方案")
        if st.form_submit_button("💾 保存", type="primary"):
            if new_code.strip() and new_solution.strip():
                upsert_solution(new_code.strip(), new_solution.strip())
                st.success(f"已保存 {new_code.upper()} 的专家方案")
                st.rerun()
            else:
                st.warning("请填写完整信息")

# ===================== 💡 运维指南 =====================
elif page == "💡 运维指南":
    st.markdown("---")

    # 按严重等级分类统计
    all_kb = get_all(client)
    red_entries = [e for e in all_kb if e.get("severity") == "RED"]
    yellow_entries = [e for e in all_kb if e.get("severity") == "YELLOW"]
    green_entries = [e for e in all_kb if e.get("severity") == "GREEN"]

    st.subheader("⚠️ 故障处理优先级指南")

    if red_entries:
        with st.status("🔴 高危故障 — 立即处理", state="error", expanded=True):
            for e in red_entries:
                st.markdown(f"- **{e['error_code']}**（{e.get('phenomenon','')}）：{e.get('solution','')}")

    if yellow_entries:
        with st.status("🟡 中危故障 — 尽快处理", state="running", expanded=True):
            for e in yellow_entries:
                st.markdown(f"- **{e['error_code']}**（{e.get('phenomenon','')}）：{e.get('solution','')}")

    if green_entries:
        with st.status("🟢 低危/已恢复 — 持续监控", state="complete", expanded=True):
            for e in green_entries:
                st.markdown(f"- **{e['error_code']}**（{e.get('phenomenon','')}）：{e.get('solution','')}")

    # 通用注意事项
    st.markdown("---")
    st.subheader("📌 通用运维注意事项")
    st.markdown("""
1. **高危告警（RED）** 触发后应立即停机检查，避免设备二次损伤
2. **中危告警（YELLOW）** 需在当班内完成排查，记录处理过程
3. **低危/恢复（GREEN）** 保持监控，确认指标回归正常范围
4. 所有故障处理完毕后，务必通过 `Learn:` 指令沉淀专家经验
5. 定期审核「专家收藏」中的方案，确保时效性
6. 导出排查报告存档，便于后续审计与复盘
    """)

    # 案例上传入口
    st.markdown("---")
    st.subheader("📤 上传案例文件")
    st.caption("格式：[问题描述] - [解决方法]")
    case_file = st.file_uploader("CSV / TXT", type=["csv", "txt"], key="guide_case_upload")
    if case_file:
        raw = case_file.read().decode("utf-8")
        cases = []
        if case_file.name.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(raw))
            for row in reader:
                problem = row.get("problem") or row.get("问题描述", "")
                solution = row.get("solution") or row.get("解决方法", "")
                if problem and solution:
                    cases.append({"problem": problem.strip(), "solution": solution.strip()})
        else:
            for line in raw.strip().splitlines():
                line = line.strip()
                if " - " in line:
                    parts = line.split(" - ", 1)
                    if len(parts) == 2 and parts[0].strip() and parts[1].strip():
                        cases.append({"problem": parts[0].strip(), "solution": parts[1].strip()})
        if cases:
            st.info(f"解析到 {len(cases)} 条案例")
            if st.button("导入案例库", type="primary"):
                count = add_cases(cases, client)
                st.success(f"已导入 {count} 条")
        else:
            st.warning("未解析出有效案例")
