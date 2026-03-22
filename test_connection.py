import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("DEEPSEEK_API_KEY")
BASE_URL = "https://api.cc-switch.com/v1"

try:
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "gpt-3.5-turbo",
            "messages": [{"role": "user", "content": "Hello"}]
        },
        timeout=30
    )
    result = response.json()
    print("Success!")
    print(f"Response: {result['choices'][0]['message']['content']}")
except Exception as e:
    print(f"Failed: {e}")

