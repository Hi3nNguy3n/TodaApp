import requests
import json
def change_user(user_id: int, target_id: str):
    url = "https://autonap.napxu247.com/change-user"
    headers = {
        "accept": "application/json",
        "Content-Type": "application/json"
    }
    payload = {
        "user_id": user_id,
        "target_id": target_id
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        print("✅ Thay đổi user thành công:")
        return response.json()
    else:
        print(f"❌ Lỗi khi thay đổi user: {response.status_code}")
        return response.text

# Ví dụ sử dụng:
# if(change_user(1, "83954558")):
#     print("hello")
# else:
#     print("đasa")

