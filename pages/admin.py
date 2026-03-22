import streamlit as st
import os
import sys
import json
import csv
import io

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.vector_store import get_all, add_entry, init_collection

st.set_page_config(page_title="知识库管理", layout="wide")
st.title("知识库管理后台")


@st.cache_resource
def get_chroma_client():
    import chromadb
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return chromadb.PersistentClient(path=os.path.join(base_dir, "data", "chroma_db"))


client = get_chroma_client()
init_collection(client)

tab_browse, tab_add, tab_upload = st.tabs(["浏览知识库", "新增条目", "批量上传"])

# --- Tab 1: 浏览 ---
with tab_browse:
    entries = get_all(client)
    if entries:
        st.dataframe(entries, use_container_width=True)
        st.caption(f"共 {len(entries)} 条记录")
    else:
        st.info("知识库为空。")

# --- Tab 2: 新增 ---
with tab_add:
    with st.form("add_entry_form"):
        error_code = st.text_input("错误码 (如 ERR_011)")
        keywords = st.text_input("关键词 (逗号分隔)")
        phenomenon = st.text_input("现象描述")
        solution = st.text_area("解决方案")
        severity = st.selectbox("严重程度", ["RED", "YELLOW", "GREEN"])
        line = st.text_input("产线 (如 Line_A1)")
        submitted = st.form_submit_button("添加", type="primary")

    if submitted:
        if not error_code or not phenomenon or not solution:
            st.error("错误码、现象描述、解决方案为必填项。")
        else:
            entry = {
                "error_code": error_code.strip(),
                "keywords": [k.strip() for k in keywords.split(",") if k.strip()],
                "phenomenon": phenomenon.strip(),
                "solution": solution.strip(),
                "severity": severity,
                "line": line.strip(),
            }
            add_entry(entry, client)
            st.success(f"已添加：{error_code}")
            st.cache_resource.clear()
            st.rerun()

# --- Tab 3: 批量上传 ---
with tab_upload:
    uploaded = st.file_uploader("上传文件 (.json / .csv / .txt)", type=["json", "csv", "txt"])
    if uploaded:
        content = uploaded.read().decode("utf-8")
        entries_to_add = []

        if uploaded.name.endswith(".json"):
            data = json.loads(content)
            if isinstance(data, list):
                entries_to_add = data
            elif isinstance(data, dict) and "knowledge_base" in data:
                entries_to_add = data["knowledge_base"]

        elif uploaded.name.endswith(".csv"):
            reader = csv.DictReader(io.StringIO(content))
            for row in reader:
                entry = dict(row)
                if "keywords" in entry and isinstance(entry["keywords"], str):
                    entry["keywords"] = [k.strip() for k in entry["keywords"].split(";")]
                entries_to_add.append(entry)

        elif uploaded.name.endswith(".txt"):
            # 每行一条 JSON
            for line_text in content.strip().splitlines():
                line_text = line_text.strip()
                if line_text:
                    try:
                        entries_to_add.append(json.loads(line_text))
                    except json.JSONDecodeError:
                        pass

        if entries_to_add:
            st.write(f"解析到 {len(entries_to_add)} 条记录，预览：")
            st.dataframe(entries_to_add[:5], use_container_width=True)
            if st.button("确认导入", type="primary"):
                count = 0
                required = {"error_code", "phenomenon", "solution", "severity", "line"}
                for e in entries_to_add:
                    if required.issubset(e.keys()):
                        if "keywords" not in e:
                            e["keywords"] = []
                        add_entry(e, client)
                        count += 1
                st.success(f"成功导入 {count} 条记录。")
                st.cache_resource.clear()
                st.rerun()
        else:
            st.warning("未能从文件中解析出有效条目。")
