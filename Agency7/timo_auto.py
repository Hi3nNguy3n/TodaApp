import requests
import json
import time
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="Timo Transaction API")

class TimoRequest(BaseModel):
    username: str
    password: str
    accountNo: str = "9021585729063"
    rows: int = 10
    action: str = "transactions"

def login_and_get_token(username, password):
    print(f"Đang tiến hành đăng nhập cho: {username}...")
    login_url = "https://app2.timo.vn/login"
    login_headers = {
        "Accept": "application/json, text/plain",
        "Content-Type": "application/json; charset=UTF-8",
        "Origin": "https://my.timo.vn",
        "Referer": "https://my.timo.vn/",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.3.1 Safari/605.1.15",
        "x-gofs-context-id": "53262017c129efc5b45214ce69677df5ad722150c36f4d904dd432d7ee494d97.0442faf6-9f1b-47b2-96f7-58228e75fbf3",
        "x-timo-devicereg": "65d27454789753160fab1dfb649eceaa:WEB:WEB:309:WEB:desktop:safari"
    }

    login_payload = {
        "username": username,
        "password": password,
        "lang": "vn"
    }
    
    try:
        res = requests.post(login_url, headers=login_headers, json=login_payload)
        res_data = res.json()
        
        if res.status_code == 200 and res_data.get("code") == 200:
            token = res.headers.get("token") or res_data.get("data", {}).get("token")
            context_id = res.headers.get("x-gofs-context-id")
            if token:
                print("✅ Đăng nhập thành công! Đã lấy được Token mới.")
                return token, context_id
    except Exception as e:
        print("Lỗi khi đăng nhập:", e)
        
    return None

def fetch_transactions_api(username, password, account_no="9021585729063"):
    result_login = login_and_get_token(username, password)
    if not result_login:
        return {"success": 0, "results": []}
        
    token, context_id = result_login
    time.sleep(1)

    print(f"Đang gọi API lấy danh sách giao dịch cho tài khoản {account_no}...")
    url = "https://app2.timo.vn/user/account/transaction/list"

    headers = {
        "Accept": "application/json, text/plain",
        "Content-Type": "application/json; charset=UTF-8",
        "Origin": "https://my.timo.vn",
        "Referer": "https://my.timo.vn/",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.3.1 Safari/605.1.15",
        "token": token,
        "x-gofs-context-id": "53262017c129efc5b45214ce69677df5ad722150c36f4d904dd432d7ee494d97.0442faf6-9f1b-47b2-96f7-58228e75fbf3",
        "x-timo-devicekey": "65d27454789753160fab1dfb649eceaa:WEB:WEB:309:WEB:desktop:safari"
    }

    payload = {
        "format": "group",
        "index": 0,
        "offset": -1,
        "accountNo": account_no,
        "accountType": "1025",
        "fromDate": (datetime.now() - timedelta(days=30)).strftime("%d/%m/%Y"),
        "toDate": datetime.now().strftime("%d/%m/%Y")
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        data = response.json()
        
        formatted_results = []
        if data.get("success") and "data" in data and "items" in data["data"]:
            for item_group in data["data"]["items"]:
                for txn in item_group.get("item", []):
                    if txn.get("txnType") == "IncomingTransfer":
                        ref_no = txn.get("refNo", "")
                        # Ép kiểu Mã Giao Dịch thành số nguyên 64-bit để code C# không bị lỗi Deserialize
                        num_ref = "".join(filter(str.isdigit, ref_no))
                        txn_number = int(num_ref) if num_ref else 0

                        formatted_results.append({
                            "type": "IN",
                            "amount": txn.get("txnAmount", 0),
                            "description": txn.get("txnDesc", ""),
                            "transactionNumber": txn_number,
                            "accountName": txn.get("txnAccountDisplayName", ""),
                            "receiverName": "Timo"
                        })
        return {"success": 1, "results": formatted_results}
            
    except Exception as e:
        print("Có lỗi xảy ra khi lấy giao dịch Timo:", e)
        return {"success": 0, "results": []}

# API Endpoint (Microservice)
@app.post("/transactions")
def api_get_transactions(req: TimoRequest):
    result = fetch_transactions_api(req.username, req.password, req.accountNo)
    return result

# Tương thích ngược: Hàm gọi trực tiếp (như cũ) nếu vẫn muốn chạy dạng Function thẳng trong file getTransaction.py
def get_timo_transactions():
    return fetch_transactions_api("0332728136", "60d30a83ae95f004d7ac5dc16368d07f8a4e2a149fb049c081f502495f6ecc36103c6afbdbcd34ce18e721a7044d49e332f640bb8c8cd066549626210fee12c4", "9021585729063")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
