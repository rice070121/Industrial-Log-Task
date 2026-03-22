import json
import os
import chromadb

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_CHROMA_PATH = os.path.join(_BASE_DIR, "data", "chroma_db")
_KB_PATH = os.path.join(_BASE_DIR, "data", "knowledge_base.json")
_COLLECTION_NAME = "knowledge_base"
_CASES_COLLECTION = "cases"


def _get_client():
    return chromadb.PersistentClient(path=_CHROMA_PATH)


def _entry_to_document(entry):
    keywords = " ".join(entry.get("keywords", []))
    return f"{entry['error_code']} {entry['phenomenon']} {keywords}"


def _entry_metadata(entry):
    return {
        "error_code": entry["error_code"],
        "phenomenon": entry["phenomenon"],
        "solution": entry["solution"],
        "severity": entry["severity"],
        "line": entry["line"],
    }


def init_collection(client=None):
    """初始化集合，首次运行时从 knowledge_base.json 导入种子数据。"""
    client = client or _get_client()
    collection = client.get_or_create_collection(name=_COLLECTION_NAME)

    if collection.count() == 0:
        with open(_KB_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        entries = data.get("knowledge_base", [])
        if entries:
            ids = [e["error_code"] for e in entries]
            documents = [_entry_to_document(e) for e in entries]
            metadatas = [_entry_metadata(e) for e in entries]
            collection.add(ids=ids, documents=documents, metadatas=metadatas)

    return collection


_collection_cache = {}


def _get_collection(client, name):
    """缓存 collection 对象，避免重复 get_or_create 调用。"""
    key = (id(client), name)
    if key not in _collection_cache:
        _collection_cache[key] = client.get_or_create_collection(name=name)
    return _collection_cache[key]


def search(query, n=3, client=None):
    """向量语义检索，返回匹配条目列表。"""
    client = client or _get_client()
    init_collection(client)  # 确保已初始化（首次运行导入数据）
    collection = _get_collection(client, _COLLECTION_NAME)
    results = collection.query(query_texts=[query], n_results=n)

    matches = []
    if results and results["metadatas"]:
        for meta, dist in zip(results["metadatas"][0], results["distances"][0]):
            entry = dict(meta)
            entry["distance"] = dist
            matches.append(entry)
    return matches


def add_entry(entry, client=None):
    """新增单条知识。"""
    collection = init_collection(client)
    doc_id = entry["error_code"]
    existing = collection.get(ids=[doc_id])
    if existing and existing["ids"]:
        collection.delete(ids=[doc_id])
    collection.add(
        ids=[doc_id],
        documents=[_entry_to_document(entry)],
        metadatas=[_entry_metadata(entry)],
    )


def get_all(client=None):
    """获取全部条目（管理页面用）。"""
    collection = init_collection(client)
    results = collection.get()
    entries = []
    if results and results["metadatas"]:
        for id_, meta in zip(results["ids"], results["metadatas"]):
            entry = dict(meta)
            entry["id"] = id_
            entries.append(entry)
    return entries


# --- 案例库 ---

def _init_cases_collection(client=None):
    """初始化案例库集合。"""
    client = client or _get_client()
    return _get_collection(client, _CASES_COLLECTION)


def add_cases(cases, client=None):
    """批量导入案例。每条案例: {"problem": "...", "solution": "..."}"""
    collection = _init_cases_collection(client)
    ids = []
    documents = []
    metadatas = []
    base_count = collection.count()
    for i, case in enumerate(cases):
        case_id = f"case_{base_count + i}"
        ids.append(case_id)
        documents.append(case["problem"])
        metadatas.append({"problem": case["problem"], "solution": case["solution"]})
    if ids:
        collection.add(ids=ids, documents=documents, metadatas=metadatas)
    return len(ids)


def search_cases(query, n=3, client=None):
    """从案例库中语义检索最相关的解决方案。"""
    collection = _init_cases_collection(client)
    if collection.count() == 0:
        return []
    results = collection.query(query_texts=[query], n_results=min(n, collection.count()))
    matches = []
    if results and results["metadatas"]:
        for meta, dist in zip(results["metadatas"][0], results["distances"][0]):
            entry = dict(meta)
            entry["distance"] = dist
            matches.append(entry)
    return matches


def get_all_cases(client=None):
    """获取全部案例。"""
    collection = _init_cases_collection(client)
    results = collection.get()
    entries = []
    if results and results["metadatas"]:
        for id_, meta in zip(results["ids"], results["metadatas"]):
            entry = dict(meta)
            entry["id"] = id_
            entries.append(entry)
    return entries
