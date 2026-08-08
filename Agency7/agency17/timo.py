import requests
import time
import random
import base64
import threading

# TICKET/COMMON_HEADERS là state global dùng chung cho mọi lần gọi run_transfer().
# Nếu 2 luồng gọi run_transfer() cùng lúc (VD: 1 luồng xử lý "tm" từ ACB polling,
# 1 luồng khác xử lý hàng đợi Napsugo24h) sẽ đè ticket của nhau -> lỗi "ticketExpire".
# Khoá này đảm bảo tại 1 thời điểm chỉ có 1 lệnh chuyển tiền Timo chạy.
_RUN_TRANSFER_LOCK = threading.Lock()

# =========================
# CONFIG
# =========================

TICKET = "website402a72cfacc2021e3f28b73287ccb905"

USER_ID = "177271547278"

TRANSFER_AMOUNT = 50

PASSWORD = "123456"

BASE_URL = "https://g4bms.touchchat.me"

# =========================
# COMMON
# =========================

session = requests.Session()

COMMON_HEADERS = {
    "accept": "application/json",
    "content-type": "application/json",
    "origin": "https://www.timo.club",
    "referer": "https://www.timo.club/",
    "lang": "en_US",
    "ticket": TICKET,
    "user-agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/148.0.0.0 Safari/537.36"
    )
}


def generate_request_id():
    return f"req_{int(time.time()*1000)}_{random.randint(1000,9999)}"


# =========================
# STEP 0 - LOGIN
# =========================

def login():
    global TICKET
    url = f"{BASE_URL}/website-frontend/v1/auth/login"
    params = {
        "distinctRequestId": generate_request_id()
    }
    payload = {
        "loginType": 6,
        "thirdToken": "",
        "verifyCode": "FUNYYWEFX0tsJ+NqMUjfIg==",
        "timoId": "",
        "email": "Namthi837@gmail.com"
    }
    
    headers = COMMON_HEADERS.copy()
    headers.pop("ticket", None)
    
    try:
        response = session.post(
            url,
            params=params,
            headers=headers,
            json=payload,
            timeout=30
        )
        
        print("\n===== LOGIN RESPONSE =====")
        print("STATUS:", response.status_code)
        print(response.text)
        
        data = response.json()
        if data.get("success"):
            new_ticket = response.headers.get("ticket")
            if not new_ticket:
                new_ticket = data.get("data", {}).get("ticket") if data.get("data") else None
            
            if new_ticket:
                TICKET = new_ticket
                COMMON_HEADERS["ticket"] = TICKET
                print(f"Login successful. New TICKET: {TICKET}")
                return True
            else:
                print("Login succeeded but no ticket found in response.")
        else:
            print(f"Login failed: {data.get('msg')}")
    except Exception as e:
        print(f"Login request failed: {e}")
    
    return False


# =========================
# STEP 1 - GET USER INFO
# =========================

def get_user_info(user_id):
    url = f"{BASE_URL}/website-frontend/v1/tradeCommon/getUserInfoByUserIdInScene"

    params = {
        "distinctRequestId": generate_request_id()
    }

    payload = {
        "userIdStr": user_id
    }

    response = session.post(
        url,
        params=params,
        headers=COMMON_HEADERS,
        json=payload,
        timeout=30
    )

    print("\n===== USER INFO RESPONSE =====")
    print("STATUS:", response.status_code)
    print(response.text)

    try:
        data = response.json()
    except:
        return None

    return data


# =========================
# STEP 2 - TRANSFER
# =========================

def transfer_money(payee_uuid, amount, password):
    url = f"{BASE_URL}/website-frontend/v1/tradeMerchantTransfer/transfer"

    params = {
        "distinctRequestId": generate_request_id()
    }

    encoded_password = base64.b64encode(
        password.encode()
    ).decode()

    payload = {
        "orderAmount": amount,
        "payeeUuid": payee_uuid,
        "password": encoded_password
    }

    response = session.post(
        url,
        params=params,
        headers=COMMON_HEADERS,
        json=payload,
        timeout=30
    )

    print("\n===== TRANSFER RESPONSE =====")
    print("STATUS:", response.status_code)
    print(response.text)

    return response


# =========================
# WRAPPER FUNCTION
# =========================

def run_transfer(target_user_id, amount):
    """Khoá _RUN_TRANSFER_LOCK trước khi chuyển, tránh 2 luồng đè ticket của nhau."""
    with _RUN_TRANSFER_LOCK:
        return _run_transfer_locked(target_user_id, amount)


def _run_transfer_locked(target_user_id, amount):
    """
    Thực hiện quy trình chuyển tiền:
    1. Login để lấy ticket mới
    2. Lấy thông tin user để tìm payee_uuid
    3. Chuyển tiền với số lượng chỉ định
    """
    print(f"\n--- STARTING TRANSFER TO {target_user_id} (Amount: {amount}) ---")
    
    # Bắt buộc login trước mỗi lần nạp
    print("Forcing login before transfer...")
    if not login():
        print("Login failed. Cannot proceed.")
        return False

    # Bước 1: Lấy thông tin user
    user_info = get_user_info(target_user_id)
    if not user_info:
        print("Failed to get user info")
        return False

    try:
        # Lấy userUuid từ response thực tế
        payee_uuid = user_info["data"]["userUuid"]
    except Exception as e:
        print(f"Cannot find payee uuid for {target_user_id}")
        print(e)
        return False

    print("PAYEE UUID FOUND:", payee_uuid)

    # Bước 2: Chuyển tiền
    response = transfer_money(
        payee_uuid=payee_uuid,
        amount=amount,
        password=PASSWORD
    )
    
    if response and response.status_code == 200:
        data = response.json()
        if data.get("success"):
            print("Transfer process completed successfully.")
            return True
    
    print("Transfer failed.")
    return False


# =========================
# MAIN FLOW
# =========================

# if __name__ == "__main__":
#     # Ví dụ sử dụng: Chuyển cho USER_ID với TRANSFER_AMOUNT từ Config
#     run_transfer(178346520396, 55)