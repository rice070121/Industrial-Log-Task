import os
import json
import pycurl
from io import BytesIO
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = "https://api.cc-switch.com/v1/chat/completions"

buffer = BytesIO()
c = pycurl.Curl()

data = json.dumps({
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello"}]
})

c.setopt(c.URL, BASE_URL)
c.setopt(c.PROXY, "127.0.0.1:7890")
c.setopt(c.POST, 1)
c.setopt(c.POSTFIELDS, data)
c.setopt(c.HTTPHEADER, [
    f"Authorization: Bearer {API_KEY}",
    "Content-Type: application/json"
])
c.setopt(c.WRITEDATA, buffer)
c.setopt(c.SSL_VERIFYPEER, 0)
c.setopt(c.SSL_VERIFYHOST, 0)
c.setopt(c.TIMEOUT, 30)

try:
    c.perform()
    c.close()

    result = json.loads(buffer.getvalue().decode('utf-8'))
    print("Success!")
    print(f"Response: {result['choices'][0]['message']['content']}")
except Exception as e:
    print(f"Failed: {e}")
