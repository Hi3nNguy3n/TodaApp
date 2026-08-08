import requests
import time
import threading
from oauth2client.service_account import ServiceAccountCredentials
import gspread

def get_token_from_sheets():
    try:
        scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
        creds = ServiceAccountCredentials.from_json_keyfile_name("crawlyt-442807-652516dbebf2.json", scope)
        client = gspread.authorize(creds)
        
        sheet = client.open_by_key("1vpjq2OcUNgEtkYkJvADGm5c3lDILppt5wmR6bHGrE_4").worksheet("token")  # Cập nhật tên Google Sheet và Sheet
        token = sheet.cell(1, 1).value  # Đọc token từ ô A2 (dòng 2, cột 1)
        return token
    except Exception as e:
        print("Lỗi khi lấy token từ Google Sheets:", e)
        return None

# Token cần thay đổi nếu hết hạn
TOKEN  = get_token_from_sheets() or "TOKEN_MẶC_ĐỊNH"
UID = "42881090"

# Headers chung
HEADERS = {
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "x-token": TOKEN,
    "uid": "42881090"
}

# Cookies
COOKIES = {"x-token": TOKEN}
def update_token_periodically():
    global TOKEN, HEADERS, COOKIES
    while True:
        new_token = get_token_from_sheets()
        if new_token:
            TOKEN = new_token
            HEADERS["x-token"] = TOKEN
            COOKIES["x-token"] = TOKEN
            # print("Token được cập nhật:", TOKEN)
        time.sleep(600)  # Cập nhật mỗi 10 phút

# Chạy luồng cập nhật token
threading.Thread(target=update_token_periodically, daemon=True).start()


def check_user(target_uid):
    TOKEN  = get_token_from_sheets() or "TOKEN_MẶC_ĐỊNH"
    COOKIES = {"x-token": TOKEN}
    """
    Kiểm tra thông tin người dùng trước khi giao dịch.
    Trả về nickname nếu hợp lệ, None nếu không.
    """
    url = "https://coin-dealer.sugo.com/api/coin_dealer/check_sale_user"
    payload = {"target_uid": target_uid}
    
    response = requests.post(url, headers=HEADERS, cookies=COOKIES, json=payload)

    if response.status_code == 200:
        data = response.json()
        print("API 1 Response:", data)

        if data.get("rspHead", {}).get("code") == 0:
            return data["data"]["nickname"]
    
    print("❌ API 1 trả về lỗi hoặc không tìm thấy người dùng.")
    return None


def sell_coins(target_uid, transfer_coins):
    TOKEN  = get_token_from_sheets() or "TOKEN_MẶC_ĐỊNH"
    print(TOKEN)
    COOKIES = {"x-token": TOKEN}
    """
    Gửi coin đến target_uid với số lượng transfer_coins.
    """
    # nickname = check_user(target_uid)
    # if not nickname:
    #     print("❌ Không thể tiếp tục giao dịch.")
    #     return

    # print(f"✅ Đã xác nhận người dùng {nickname}, tiếp tục gọi API 2...")

    url = "https://coin-dealer.sugo.com/api/coin_dealer/sell_coin"
    payload = {
        "target_uid": target_uid,
        "transfer_coins": transfer_coins,
        "delay_minute": 0,
        "inputCoins": str(transfer_coins),
        "inputAmount": "1",
        "monetary_amount": "1",
        "monetary_type": 2
    }

    # Cấu hình Session với Retry
    session = requests.Session()
    retry = requests.adapters.Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[500, 502, 503, 504],
        allowed_methods=["POST"]
    )
    adapter = requests.adapters.HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)

    for attempt in range(5):  # Thử tối đa 5 lần nếu lỗi 20601 hoặc lỗi mạng/SSL
        try:
            response = session.post(url, headers=HEADERS, cookies=COOKIES, json=payload, timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    print("API 2 Response:", data)

                    if data.get("rspHead", {}).get("code") == 20601:
                        wait_time = (attempt + 1) * 60  # Tăng thời gian chờ mỗi lần thử lại
                        print(f"⚠️ Lỗi 'Do not operate frequently', chờ {wait_time} giây rồi thử lại...")
                        time.sleep(wait_time)
                        continue # Thử lại sau khi chờ
                    else:
                        return "success"
                except ValueError:
                    print(f"❌ Phản hồi không phải JSON: {response.text}")
                    return response.text
            else:
                print(f"❌ API lỗi HTTP {response.status_code}: {response.text}")
                return response.text

        except requests.exceptions.SSLError as ssl_err:
            print(f"⚠️ Lỗi SSL (Lần thử {attempt+1}/5): {ssl_err}")
            time.sleep(5) # Chờ 5s trước khi thử lại
        except requests.exceptions.RequestException as req_err:
            print(f"⚠️ Lỗi kết nối (Lần thử {attempt+1}/5): {req_err}")
            time.sleep(5)

    print("⏳ Thử lại nhiều lần nhưng vẫn lỗi, dừng giao dịch!")
    return "max retries exceeded"