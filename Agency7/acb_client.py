"""Python port of acb/index.php - gọi thẳng API ACB, không qua PHP/HTTP trung gian nữa."""

import hashlib
import json
import os
import re
import uuid
from urllib.parse import quote

import requests

from conn import execute_mysql, query_mysql

CLIENT_ID = "iuSuHYVufIUuNIREV0FB9EoLn9kHsDbm"

ACB_LOGIN_URL = "https://apiapp.acb.com.vn/mb/v2/auth/tokens"
ACB_BALANCE_URL = (
    "https://apiapp.acb.com.vn/mb/legacy/ss/cs/bankservice/transfers/list/account-payment"
)
ACB_NOTIFICATIONS_URL = (
    "https://apiapp.acb.com.vn/mb/legacy/ss/cs/bankservice/v2/notifications"
)
ACB_TX_HISTORY_URL = (
    "https://apiapp.acb.com.vn/mb/legacy/ss/cs/person/transaction-history/list"
)
ACB_BANK_INFO_URL = "https://apiapp.acb.com.vn/mb/legacy/ss/cs/bankservice/transfers/accounts/{account_number}"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/85.0.4183.26 Safari/537.36 Edg/85.0.564.13"
)


def _db_config():
    return {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT", 3306)),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("ACB_DB_NAME", "ACB"),
    }


def _ensure_table_exists(db_config):
    create_sql = """
    CREATE TABLE IF NOT EXISTS acb (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(255) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL,
        token TEXT,
        data LONGTEXT,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    );
    """
    try:
        execute_mysql(create_sql, db_config)
    except Exception as e:
        print("⚠️ _ensure_table_exists warning:", e)


def _headers(token=None):
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Host": "apiapp.acb.com.vn",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"bearer {token}"
    return headers


def transaction_history_headers(token=None):
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Host": "apiapp.acb.com.vn",
        "User-Agent": "ACB-MBA/3 CFNetwork/1490.0.4 Darwin/23.2.0",
        "Accept-Language": "vi",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "x-device-id": "",
        "x-app-version": "3.52.0",
    }
    if token:
        headers["Authorization"] = f"bearer {token}"
    return headers


def parse_transaction_type(message: str) -> str:
    """Xác định loại giao dịch từ nội dung thông báo: dấu ngay sau "(VND)".
    '+' => 'C' (cộng tiền / Credit), '-' => 'D' (trừ tiền / Debit).
    """
    if not message:
        return ""
    m = re.search(r"\(VND\)\s*([+\-])", message)
    if m:
        return "D" if m.group(1) == "-" else "C"
    return ""


def parse_account_number(message: str) -> str:
    """Tách số tài khoản trong nội dung: số đứng sau "TK", trước "(VND)".
    Ví dụ: "ACB: TK 6554141(VND) + 2,000..." => "6554141".
    """
    if not message:
        return ""
    m = re.search(r"TK\s*(\d+)\s*\(VND\)", message, re.IGNORECASE)
    if m:
        return m.group(1)
    return ""


def extract_transaction_content(message: str) -> str:
    """Bóc tách nội dung chuyển khoản thực tế (nội dung nằm sau 'GD:')."""
    if not message:
        return ""
    parts = re.split(r"\bGD\s*:\s*", message, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) > 1:
        return parts[1].strip()
    return message


def parse_transaction_number(item_id, message="", created_at=0):
    """Trích xuất số giao dịch nguyên (int) phù hợp với cột transactionNumber (INT) trong DB.
    Ưu tiên tách số GD dạng GD-xxxxxx trong nội dung message.
    Nếu không có sẽ hash mã id (UUID) thành số nguyên dương 32-bit cố định.
    """
    if message:
        m = re.search(r"GD[-:\s]*(\d{4,10})\b", message, re.IGNORECASE)
        if m:
            val = int(m.group(1))
            if 0 < val <= 2147483647:
                return val

    if item_id:
        h = int(hashlib.md5(str(item_id).encode()).hexdigest(), 16)
        return (h % 2000000000) + 1

    return (int(created_at) // 1000) % 2000000000 + 1


def login_acb(username, password):
    payload = {"clientId": CLIENT_ID, "username": username, "password": password}
    try:
        resp = requests.post(
            ACB_LOGIN_URL, headers=_headers(), json=payload, timeout=20
        )
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def get_balance(token):
    """Lấy số dư tài khoản từ endpoint getBalance."""
    try:
        resp = requests.get(ACB_BALANCE_URL, headers=_headers(token), timeout=20)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def get_transactions_2(token, page=0, size=20, transaction_type=""):
    """Lấy giao dịch từ notifications và convert chuẩn 100% sang định dạng dictionary cũ của ACB."""
    url = f"{ACB_NOTIFICATIONS_URL}?page={quote(str(page))}&size={quote(str(size))}&language=vi"
    headers = transaction_history_headers(token)
    headers["Content-Type"] = "application/json; charset=utf-8"
    try:
        resp = requests.get(url, headers=headers, timeout=20)
        res = resp.json()
        if isinstance(res, dict) and isinstance(res.get("data"), list):
            items = []
            for item in res["data"]:
                msg = item.get("message", "")
                tx_type = parse_transaction_type(msg) or item.get("type", "")
                acc_num = parse_account_number(msg) or item.get("accountNumber", "")
                created_at = item.get("createdAt", 0)
                item_id = item.get("id", "")

                mapped_type = "IN" if tx_type == "C" else ("OUT" if tx_type == "D" else tx_type)

                amount_val = item.get("amount", 0)
                if isinstance(amount_val, str):
                    try:
                        amount_val = int(float(amount_val))
                    except ValueError:
                        pass

                tx_num = parse_transaction_number(item_id, msg, created_at)
                clean_desc = extract_transaction_content(msg)

                # Chuẩn hóa chuẩn xác 100% các key của format cũ
                converted_item = {
                    "accountNo": acc_num,
                    "amount": amount_val,
                    "description": clean_desc or msg,
                    "transactionNumber": tx_num,
                    "type": mapped_type,
                    "accountName": "",
                    "receiverName": "",
                }

                if not transaction_type or transaction_type.upper() in (mapped_type, tx_type):
                    items.append(converted_item)
            res["data"] = items
        return res
    except Exception as e:
        return {"error": str(e)}


def get_tx_history(
    account_no,
    username,
    token,
    rows=10,
    transaction_type="",
    from_date="",
    to_date="",
    min_val="",
    max_val="",
):
    """Lấy lịch sử giao dịch truyền thống (v1)."""
    url = (
        f"{ACB_TX_HISTORY_URL}"
        f"?account={quote(str(account_no))}"
        f"&transactionType={quote(str(transaction_type))}"
        f"&from={quote(str(from_date))}"
        f"&to={quote(str(to_date))}"
        f"&min={quote(str(min_val))}"
        f"&max={quote(str(max_val))}"
    )
    body = {
        "deviceId": "EA6F288C-2109-487D-9C92-654895B35814",
        "deviceLanguage": "vi",
        "deviceModel": "Apple_iPhone 15 Pro (iPhone16,1)",
        "deviceToken": "ffZ6sTmnH0MciB4DjKYxeH:APA91bF8_TYymXNHYiFfwS6wGBznQfJ9P5Wv0aoi6EY8iRiwYKYTm_EuncGJXd76EC19lH87HXlfRmzAYCyx7p8G3DfgcFGFnfhWz19UdScbMX79-4tFZleuTTaUUTdwquzDXke7Nk23",
        "deviceName": "iPhone",
        "deviceOsType": "IOS",
        "osVersion": "17.2.1",
        "userName": username,
    }
    headers = transaction_history_headers(token)
    headers["x-conversation-id"] = str(uuid.uuid4())
    headers["x-request-id"] = str(uuid.uuid4())
    headers["apikey"] = "CQk6S5usauGmMgMYLGqCuDtgtqIM8FI1"
    headers["Content-Type"] = "application/json; charset=utf-8"
    try:
        resp = requests.request("GET", url, headers=headers, json=body, timeout=20)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def get_bank_info(bank_code, account_number, account_no, token):
    url = ACB_BANK_INFO_URL.format(account_number=account_number)
    url += f"?bankCode={bank_code}&accountNumber={account_no}"
    try:
        resp = requests.get(url, headers=_headers(token), timeout=20)
        return resp.json()
    except Exception as e:
        return {"error": str(e)}


def _load_user(username):
    db_cfg = _db_config()
    try:
        rows = query_mysql(
            "SELECT * FROM acb WHERE username = %s LIMIT 1", db_cfg, (username,)
        )
        return rows[0] if rows else None
    except Exception as e:
        if "1146" in str(e) or "doesn't exist" in str(e):
            _ensure_table_exists(db_cfg)
        else:
            print("⚠️ _load_user DB warning:", e)
        return None


def _do_login(username, password):
    if not username or not password:
        return {"success": 0, "msg": "Vui lòng nhập đầy đủ thông tin"}

    res = login_acb(username, password)
    if isinstance(res, dict) and res.get("accessToken"):
        token = res["accessToken"]
        try:
            db_config = _db_config()
            user = _load_user(username)
            data_json = json.dumps(res)
            if not user:
                execute_mysql(
                    "INSERT INTO acb (username, password, token, data) VALUES (%s, %s, %s, %s)",
                    db_config,
                    (username, password, token, data_json),
                )
            else:
                execute_mysql(
                    "UPDATE acb SET username=%s, password=%s, token=%s, data=%s WHERE id=%s",
                    db_config,
                    (username, password, token, data_json, user["id"]),
                )
        except Exception as e:
            print("⚠️ DB save warning:", e)

        return {"success": 1, "msg": "Đăng nhập thành công", "token": token}

    if isinstance(res, dict) and "AcquireLockFailedException" in str(res):
        return {
            "success": 0,
            "msg": "Hệ thống ACB bị khóa tạm thời do gửi quá nhiều yêu cầu đăng nhập liên tục. Vui lòng chờ 1-2 phút rồi thử lại.",
            "error": res,
        }

    return {"success": 0, "msg": res}


def get_balance_info(username, password):
    """Tương đương action 'balance' trong acb/index.php."""
    if not username or not password:
        return {"success": 0, "msg": "Vui lòng nhập đầy đủ thông tin"}

    token = None
    user = _load_user(username)
    if user and isinstance(user, dict):
        token = user.get("token")

    if not token:
        res = _do_login(username, password)
        if not res.get("success"):
            return res
        token = res.get("token")

    if not token:
        return {"success": 0, "msg": "Không thể lấy token đăng nhập ACB"}

    res = get_balance(token)
    if isinstance(res, dict) and "data" in res:
        return {"success": 1, "results": res["data"]}

    if isinstance(res, dict) and (
        res.get("exp")
        or res.get("message") == "Unauthorized"
        or res.get("message") == "Forbidden: requests are not allowed"
    ):
        res_login = _do_login(username, password)
        if not res_login.get("success"):
            return res_login
        token = res_login.get("token")
        if not token:
            return {"success": 0, "msg": "Không thể lấy token đăng nhập ACB"}

        res = get_balance(token)
        if isinstance(res, dict) and "data" in res:
            return {"success": 1, "results": res["data"]}

    return {"success": 0, "msg": res}


def get_transactions(
    username,
    password,
    account_no="",
    rows=20,
    transaction_type="",
    from_date="",
    to_date="",
    min_val="",
    max_val="",
    page=0,
    use_notifications=True,
):
    """Tương đương ACB::getTransactions2 / action 'transactions' trong acb/index.php.
    Mặc định use_notifications=True sử dụng API notifications v2 mới nhất của ACB.
    Nếu use_notifications=False sẽ sử dụng API transaction-history v1 cũ.
    """
    if not username or not password:
        return {"success": 0, "msg": "Vui lòng nhập đầy đủ thông tin"}

    token = None
    user = _load_user(username)
    if user and isinstance(user, dict):
        token = user.get("token")

    if not token:
        res = _do_login(username, password)
        if not res.get("success"):
            return res
        token = res.get("token")

    if not token:
        return {"success": 0, "msg": "Không thể lấy token đăng nhập ACB"}

    def _fetch_data(tok):
        if use_notifications:
            return get_transactions_2(
                tok, page=page, size=rows, transaction_type=transaction_type
            )
        else:
            return get_tx_history(
                account_no,
                username,
                tok,
                rows=rows,
                transaction_type=transaction_type,
                from_date=from_date,
                to_date=to_date,
                min_val=min_val,
                max_val=max_val,
            )

    res = _fetch_data(token)
    if isinstance(res, dict) and res.get("data") is not None:
        return {"success": 1, "results": res["data"]}

    if isinstance(res, dict) and (
        res.get("exp")
        or res.get("message") == "Unauthorized"
        or res.get("message") == "Forbidden: requests are not allowed"
    ):
        res_login = _do_login(username, password)
        if not res_login.get("success"):
            return res_login
        token = res_login.get("token")
        if not token:
            return {"success": 0, "msg": "Không thể lấy token đăng nhập ACB"}

        res = _fetch_data(token)
        if isinstance(res, dict) and res.get("data") is not None:
            return {"success": 1, "results": res["data"]}

    return {"success": 0, "msg": res}


def get_bank_account_info(username, password, bank_code, account_number, account_no):
    """Tương đương ACB::GET_BANK_INFO trong acb/index.php."""
    token = None
    user = _load_user(username)
    if user and isinstance(user, dict):
        token = user.get("token")

    if not token:
        res = _do_login(username, password)
        if not res.get("success"):
            return res
        token = res.get("token")

    if not token:
        return {"success": 0, "msg": "Không thể lấy token"}

    res = get_bank_info(bank_code, account_number, account_no, token)
    if isinstance(res, dict) and res.get("codeStatus") is not None and "data" in res:
        return {"success": 1, "results": res["data"]}

    if isinstance(res, dict) and (res.get("exp") or res.get("message") == "Unauthorized"):
        res_login = _do_login(username, password)
        if not res_login.get("success"):
            return res_login
        token = res_login.get("token")
        if token:
            res = get_bank_info(bank_code, account_number, account_no, token)
            if isinstance(res, dict) and res.get("codeStatus") is not None and "data" in res:
                return {"success": 1, "results": res["data"]}

    msg = res.get("message") if isinstance(res, dict) else res
    return {"success": msg, "msg": msg}
