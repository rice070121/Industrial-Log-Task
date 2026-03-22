import os
import ssl
import urllib.request
import json
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = "https://api.cc-switch.com/v1/chat/completions"

# 创建不验证 SSL 的上下文
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

# 设置代理
proxy = urllib.request.ProxyHandler({'http': '127.0.0.1:7890', 'https': '127.0.0.1:7890'})
opener = urllib.request.build_opener(proxy, urllib.request.HTTPSHandler(context=ctx))

data = json.dumps({
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello"}]
}).encode('utf-8')

req = urllib.request.Request(BASE_URL, data=data, headers={
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
})

try:
    response = opener.open(req, timeout=30)
    result = json.loads(response.read().decode('utf-8'))
    print("Success!")
    print(f"Response: {result['choices'][0]['message']['content']}")
except Exception as e:
    print(f"Failed: {e}")
