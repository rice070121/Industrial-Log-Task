import requests

log_text = """
Machine Error: Spindle overload detected
Warning: Coolant level low
Status: Tool change in progress
Error Code: E1234 - Axis X position limit exceeded
"""

try:
    response = requests.post(
        "http://127.0.0.1:5000/translate",
        json={"logs": log_text},
        timeout=60
    )
    result = response.json()
    if result['success']:
        print("翻译成功！")
        print("\n原文：")
        print(log_text)
        print("\n译文：")
        print(result['translation'])
    else:
        print(f"失败: {result['error']}")
except Exception as e:
    print(f"错误: {e}")
