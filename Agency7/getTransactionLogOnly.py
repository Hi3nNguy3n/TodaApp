import os
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

from conn import execute_mysql, query_mysql
from acb_client import get_transactions as acb_get_transactions

ITERATION_TIMEOUT = 30  # giây tối đa cho phép mỗi lần lấy giao dịch của 1 tài khoản


def save_transaction(tx):
    DB_CONFIG = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": 'Agency7'
    }
    check_sql = "SELECT 1 FROM transactions WHERE transactionNumber = %s LIMIT 1"
    exists = query_mysql(check_sql, DB_CONFIG, (tx.get("transactionNumber"),))

    if exists is None:
        print(f"⚠️ Lỗi kết nối khi kiểm tra giao dịch #{tx.get('transactionNumber')}. Bỏ qua.")
        return False

    if exists:
        print(f"⚠️ Giao dịch #{tx.get('transactionNumber')} đã tồn tại. Bỏ qua.")
        return False

    insert_sql = """
        INSERT IGNORE INTO transactions (
            amount, accountName, receiverName,
            transactionNumber, description, type, status, sl, nameType, created_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, 1, 0, '', CONVERT_TZ(NOW(), '+00:00', '+07:00'))
    """

    res = execute_mysql(insert_sql, DB_CONFIG, (
        tx.get("amount"), tx.get("accountName"), tx.get("receiverName"),
        tx.get("transactionNumber"), tx.get("description"), tx.get("type")
    ))
    if res:
        print(f"✅ Đã lưu giao dịch #{tx.get('transactionNumber')} thành công.")
        return True
    else:
        print(f"❌ Lỗi khi lưu giao dịch #{tx.get('transactionNumber')}.")
        return False


def get_acb_transactions(username: str, password: str, account_no: str, rows: int = 20) -> dict:
    try:
        print(f"Bắt đầu lấy giao dịch ACB cho tài khoản {username}...")
        result = acb_get_transactions(username, password, account_no, rows)
        print("result", result)

        if isinstance(result, dict) and "results" in result:
            for tx in result["results"]:
                if tx.get("type") == "IN":
                    save_transaction(tx)

        return result

    except Exception as e:
        print("❌ Lỗi không xác định khi lấy giao dịch ACB:", e)
        return {"error": str(e)}


def main_loop():
    executor = ThreadPoolExecutor(max_workers=1)
    while True:
        try:
            DB_CONFIG = {
                "host": os.getenv("DB_HOST"),
                "port": int(os.getenv("DB_PORT")),
                "user": os.getenv("DB_USER"),
                "password": os.getenv("DB_PASSWORD"),
                "database": 'Agency7'
            }
            print("🔎 Lấy danh sách tài khoản ngân hàng...")
            accounts = query_mysql("select * from AccountBank", DB_CONFIG)

            any_rate_limited = False
            if accounts:
                for item in accounts:
                    username = item.get("username")
                    password = item.get("password")
                    account_no = item.get("account_no")

                    print(f"👤 Kiểm tra giao dịch tài khoản: {username}")
                    future = executor.submit(get_acb_transactions, username, password, account_no, 20)
                    try:
                        res = future.result(timeout=ITERATION_TIMEOUT)
                        print(f"✅ Xong tài khoản: {username}")
                        if isinstance(res, dict) and isinstance(res.get("msg"), dict) and res["msg"].get("_rate_limited"):
                            any_rate_limited = True
                    except FutureTimeoutError:
                        print(f"⏱️ TIMEOUT sau {ITERATION_TIMEOUT}s khi lấy giao dịch cho {username} — bỏ qua, chuyển sang tài khoản tiếp theo.")
                        executor.shutdown(wait=False, cancel_futures=True)
                        executor = ThreadPoolExecutor(max_workers=1)
                        continue

            print("Kết thúc lọc giao dịch.")
            if any_rate_limited:
                print("⏳ Có tài khoản bị rate limit, chạy lại ngay không chờ.\n")
            else:
                print("🕒 Đợi 10 giây trước lần tiếp theo...\n")
                time.sleep(10)

        except Exception as e:
            print(f"❌ Lỗi trong vòng lặp chính: {e}")
            time.sleep(10)


def run_forever():
    while True:
        try:
            main_loop()
        except Exception as e:
            print(f"❌ Script crash với lỗi: {e}. Đang khởi động lại sau 10 giây...")
            time.sleep(10)


if __name__ == "__main__":
    run_forever()
