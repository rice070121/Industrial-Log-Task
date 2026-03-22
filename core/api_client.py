import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = "https://api.deepseek.com/v1"


def _make_session():
    s = requests.Session()
    s.headers.update({
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    })
    return s

_session = _make_session()


def call_api(messages, max_retries=3):
    """调用 DeepSeek API，支持自动重试以应对连接中断。"""
    trimmed = []
    for msg in messages:
        content = msg["content"]
        if len(content) > 4000:
            content = content[:4000] + "\n...(内容已截断)"
        trimmed.append({**msg, "content": content})

    payload = {"model": "deepseek-chat", "messages": trimmed}

    global _session
    last_err = None
    for attempt in range(max_retries):
        try:
            resp = _session.post(
                f"{BASE_URL}/chat/completions",
                json=payload,
                timeout=(15, 180),
            )
            resp.raise_for_status()
            response = resp.json()
            if "error" in response:
                raise Exception(f"API error: {response['error']}")
            return response
        except requests.exceptions.Timeout:
            last_err = "API 请求超时，请检查网络或稍后重试"
        except requests.exceptions.ChunkedEncodingError as e:
            _session = _make_session()
            last_err = f"API 请求失败：{e}"
        except requests.exceptions.ConnectionError as e:
            _session = _make_session()
            last_err = f"API 请求失败：{e}"
        except requests.exceptions.RequestException as e:
            last_err = f"API 请求失败：{e}"

        if attempt < max_retries - 1:
            time.sleep(2 ** attempt)

    raise Exception(last_err)


def call_api_stream(messages):
    """流式调用 DeepSeek API，逐字返回 token，生成器函数。"""
    trimmed = []
    for msg in messages:
        content = msg["content"]
        if len(content) > 4000:
            content = content[:4000] + "\n...(内容已截断)"
        trimmed.append({**msg, "content": content})

    payload = {"model": "deepseek-chat", "messages": trimmed, "stream": True}

    global _session
    try:
        resp = _session.post(
            f"{BASE_URL}/chat/completions",
            json=payload,
            timeout=(15, 180),
            stream=True,
        )
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8")
            if line.startswith("data: "):
                data = line[6:]
                if data.strip() == "[DONE]":
                    break
                import json
                chunk = json.loads(data)
                delta = chunk["choices"][0]["delta"].get("content", "")
                if delta:
                    yield delta
    except requests.exceptions.ChunkedEncodingError as e:
        _session = _make_session()
        raise Exception(f"API 请求失败：{e}")
    except requests.exceptions.RequestException as e:
        raise Exception(f"API 请求失败：{e}")
