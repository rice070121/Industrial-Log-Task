import os
import json
import subprocess
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")

data = {
    "model": "gpt-3.5-turbo",
    "messages": [{"role": "user", "content": "Hello"}]
}

cmd = [
    "curl",
    "-x", "http://127.0.0.1:7890",
    "-k",
    "-X", "POST",
    "https://api.cc-switch.com/v1/chat/completions",
    "-H", f"Authorization: Bearer {API_KEY}",
    "-H", "Content-Type: application/json",
    "-d", json.dumps(data),
    "--connect-timeout", "30"
]

try:
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if result.returncode == 0:
        response = json.loads(result.stdout)
        print("Success!")
        print(f"Response: {response['choices'][0]['message']['content']}")
    else:
        print(f"Failed: {result.stderr}")
except Exception as e:
    print(f"Error: {e}")
