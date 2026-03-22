import requests

try:
    response = requests.post(
        "http://127.0.0.1:5000/translate",
        json={"logs": "Hello world"},
        timeout=30
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")
