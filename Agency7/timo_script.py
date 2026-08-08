import requests
import json

def get_timo_transactions():
    url = "https://app2.timo.vn/user/account/transaction/list"

    # Thông tin các Header được lấy từ dữ liệu bạn cung cấp
    headers = {
        "Accept": "application/json, text/plain",
        "Content-Type": "application/json; charset=UTF-8",
        "Origin": "https://my.timo.vn",
        "Referer": "https://my.timo.vn/",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.3.1 Safari/605.1.15",
        "token": "eyJraWQiOiJjMmJiOTA4My0xMDU2LTQzYjAtYmQ1Yi0yODU2M2M5ZjVkZjAiLCJhbGciOiJIUzI1NiJ9.eyJqdGkiOiJBMURGSnlDRXNUNmpjWVVfOHV1MlF3IiwidWlkIjoiNTM3NGExNzYtOTVmYi00MjM4LWJmZDQtNTFhMDFkZDczNWE2In0.CQlJkICyQjVNO4VYM-dr90cp31SBMsCYsskVs8_lVQU",
        "x-gofs-context-id": "53262017c129efc5b45214ce69677df5ad722150c36f4d904dd432d7ee494d97.68fe9368-cae8-4b04-ace4-a7e65e135187",
        "x-timo-devicekey": "RfkJcZZf:WEB:WEB:309:WEB:desktop:safari"
    }

    # CHÚ Ý: Request của bạn có Content-Length là 135, nghĩa là CÓ GỬI BODY DỮ LIỆU đi (mặc dù bạn chưa copy phần Payload vào).
    # Body thường sẽ chứa {"accountNo": "...", "limit": ..., "offset": ...}
    # Bạn cần lấy JSON Payload từ tab Network đưa vào cục này:
    payload = {
        "format": "group",
        "index": 0,
        "offset": -1,
        "accountNo": "9021585729063",
        "accountType": "1025",
        "fromDate": "22/03/2025",
        "toDate": "23/03/2026"
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        print("Status code:", response.status_code)
        data = response.json()
        
        print("\n--- DANH SÁCH GIAO DỊCH NHẬN TIỀN ---")
        if data.get("success") and "data" in data and "items" in data["data"]:
            for item_group in data["data"]["items"]:
                for txn in item_group.get("item", []):
                    # Chỉ lấy giao dịch nhận tiền (IncomingTransfer)
                    if txn.get("txnType") == "IncomingTransfer":
                        desc = txn.get("txnDesc", "")
                        amount = txn.get("txnAmount", 0)
                        txn_time = txn.get("transactionTime", "")
                        
                        print(f"Thời gian : {txn_time}")
                        print(f"Số tiền   : +{amount:,.0f} đ")
                        print(f"Nội dung  : {desc}")
                        print("-" * 40)
        else:
            print("Không tìm thấy dữ liệu giao dịch hoặc token hết hạn.")
            
        return data
        
    except Exception as e:
        print("Có lỗi xảy ra:", e)

if __name__ == "__main__":
    get_timo_transactions()
