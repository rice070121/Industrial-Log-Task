import os
import urllib3
import httpx
from openai import OpenAI
from dotenv import load_dotenv

urllib3.disable_warnings()
load_dotenv()

# 使用代理，但不信任环境变量
http_client = httpx.Client(
    verify=False,
    proxy="http://127.0.0.1:7890",
    trust_env=False
)

client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.cc-switch.com/v1",
    timeout=30.0,
    http_client=http_client
)

with open("data/raw_logs.txt", "r", encoding="utf-8") as f:
    logs = f.read()

response = client.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[
        {"role": "system", "content": "将以下机床日志翻译成中文"},
        {"role": "user", "content": logs}
    ]
)

with open("data/translated_logs.txt", "w", encoding="utf-8") as f:
    f.write(response.choices[0].message.content)
