import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_api():
    print("Testing API...")
    
    # 1. Health Check
    try:
        response = requests.get(f"{BASE_URL}/")
        print(f"Server Root: {response.json()}")
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to API. Is it running?")
        return

    # 2. Recommendations
    user_id = 1
    print(f"\nRequesting recommendations for User {user_id}...")
    response = requests.get(f"{BASE_URL}/recommend/{user_id}")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.status_code} - {response.text}")

    # 3. Analytics
    print("\nRequesting Analytics Summary...")
    response = requests.get(f"{BASE_URL}/analytics/summary")
    if response.status_code == 200:
        print(json.dumps(response.json(), indent=2))
    else:
        print(f"Error: {response.status_code} - {response.text}")

if __name__ == "__main__":
    test_api()
