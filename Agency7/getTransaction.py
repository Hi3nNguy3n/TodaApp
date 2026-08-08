import requests
import os
import re
from conn import execute_mysql, query_mysql
from acb_client import get_transactions as acb_get_transactions
from tandooApp import auto_input_id, DEVICE_SERIAL
import time

HN_LAST_TIME = {}


def calc_hn_sl(amount):
    """Bậc giá quy đổi xu cho lệnh 'hn':
    <23k: (tiền-3000)/4 | <100k: tiền/4.4 | 100k-<5m: tiền/4.334 (mốc riêng: 3.120.000 = 720.000 xu) | >=5m: tiền/4.3"""
    if amount == 3120000:
        return 720000
    if amount < 23000:
        return round((amount - 3000) / 4)
    if amount < 100000:
        return round(amount / 4.4)
    if amount < 5000000:
        return round(amount / 4.334)
    return round(amount / 4.3)


def _send_coins_via_tandoo(target_id, coin_amount):
    """Gọi tandooApp.auto_input_id() để thao tác trực tiếp trên app thật qua ADB, đi xu cho ĐÚNG 1 giao dịch 'hn'."""
    try:
        return bool(auto_input_id(str(target_id), coin_amount, DEVICE_SERIAL))
    except Exception as e:
        print(f"❌ Lỗi khi gọi tandooApp cho ID {target_id}: {e}")
        return False


def _sell_one_hn_transaction(row, DB_CONFIG):
    """Khoá (status=1 -> 4) rồi gọi tandooApp để đi xu cho ĐÚNG 1 giao dịch 'hn'.
    Được gọi ngay từ get_acb_transactions khi vừa detect/save xong. LƯU Ý: không có
    vòng poll nào quét lại các giao dịch status=1 nữa — nếu đi xu thất bại, giao dịch
    revert về status=1 và sẽ NẰM YÊN đó (không tự retry), cần xử lý thủ công."""
    match = re.search(r"\bhn\s+([A-Z0-9]+)", row.get("description", "") or "", re.IGNORECASE)
    if not match:
        return
    hn_id = match.group(1)
    sl = row.get("sl") or 0

    current_time = time.time()
    last_time = HN_LAST_TIME.get(hn_id, 0)
    if current_time - last_time < 31:
        print(f"⚠️ HN ID {hn_id} vừa xử lý < 30s trước, để lần poll sau.")
        return

    # Khoá giao dịch (status=1 -> 4) TRƯỚC khi thao tác app. Nếu DB lỗi/hết
    # dung lượng ngay ở bước này thì KHÔNG được đi xu, tránh trường hợp đi xu xong
    # nhưng không ghi lại được -> vòng poll sau đọc lại status=1 -> nạp trùng.
    claimed = execute_mysql(
        "UPDATE transactions SET status=4 WHERE transactionNumber=%s AND status=1",
        DB_CONFIG, (row.get("transactionNumber"),)
    )
    if not claimed:
        print(f"🚨 DB lỗi khi khoá giao dịch #{row.get('transactionNumber')} (HN ID {hn_id}) — KHÔNG đi xu lần này để tránh nạp trùng.")
        return

    ok = _send_coins_via_tandoo(hn_id, round(sl))
    HN_LAST_TIME[hn_id] = current_time
    if ok:
        updated = execute_mysql(
            "UPDATE transactions SET status=2 WHERE transactionNumber=%s",
            DB_CONFIG, (row.get("transactionNumber"),)
        )
        if updated:
            print(f"✅ Đã đi xu cho HN ID {hn_id}, cập nhật status=2 cho giao dịch #{row.get('transactionNumber')}.")
        else:
            print(f"🚨 CẢNH BÁO: Đã đi xu THÀNH CÔNG cho HN ID {hn_id} (giao dịch #{row.get('transactionNumber')}) nhưng KHÔNG cập nhật được status=2 do lỗi DB. Giữ status=4 (không tự nạp lại), CẦN KIỂM TRA THỦ CÔNG.")
    else:
        # Thất bại (VD: ID không tồn tại, không kết nối được thiết bị...) -> trả lại status=1 để retry vòng sau
        reverted = execute_mysql(
            "UPDATE transactions SET status=1 WHERE transactionNumber=%s",
            DB_CONFIG, (row.get("transactionNumber"),)
        )
        if reverted:
            print(f"⚠️ Đi xu thất bại cho HN ID {hn_id}, trả lại status=1 (KHÔNG có vòng poll nào tự retry — cần xử lý thủ công).")
        else:
            print(f"🚨 Đi xu thất bại cho HN ID {hn_id} và không revert được status do lỗi DB — giao dịch #{row.get('transactionNumber')} giữ status=4, CẦN KIỂM TRA THỦ CÔNG.")


def CheckACB(username: str, password: str, account_no: str, rows: int = 10) -> bool:
    try:
        result = acb_get_transactions(username, password, account_no, rows=rows)
        print("result", result.get("success"))
        return result.get("success") == 1
    except Exception:
        return False


def get_acb_transactions(username: str, password: str, account_no: str, rows: int = 10) -> dict:
    DB_CONFIG = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": 'Agency28'
    }
    try:
        print(f"Bắt đầu lấy giao dịch ACB cho tài khoản {username}...")
        result = acb_get_transactions(username, password, account_no, rows)
        print("result", result)

        extracted = []
        if isinstance(result, dict) and "results" in result:
            for tx in result["results"]:
                if tx['type'] == "IN":
                    description = tx.get("description", "")
                    match = re.search(r"\bhn\s+([A-Z0-9]+)", description, re.IGNORECASE)
                    if match:
                        nameType = match.group().split(" ")[0]
                        sl = calc_hn_sl(tx["amount"])
                        tx["sm_code"] = match.group()
                        extracted.append(tx)
                        # Lưu DB rồi đi xu NGAY cho đúng giao dịch này, xong mới xử lý
                        # tiếp các giao dịch khác trong danh sách. Không có vòng poll
                        # nào retry lại sau, nên đây là lần duy nhất giao dịch được xử lý.
                        if save_transaction(tx, sl=sl, nameType=nameType):
                            _sell_one_hn_transaction(
                                {
                                    "transactionNumber": tx.get("transactionNumber"),
                                    "description": tx.get("description"),
                                    "sl": sl,
                                },
                                DB_CONFIG,
                            )
            result["filtered"] = extracted
        return result

    except requests.exceptions.RequestException as e:
        print("❌ Lỗi khi gọi API:", e)
        return {"error": str(e)}
    except Exception as e:
        print("❌ Lỗi không xác định khi lấy giao dịch ACB:", e)
        return {"error": str(e)}


def save_transaction(tx, sl=0, nameType=""):
    DB_CONFIG = {
        "host": os.getenv("DB_HOST"),
        "port": int(os.getenv("DB_PORT")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": 'Agency28'
    }
    # Kiểm tra nếu transactionNumber đã tồn tại
    check_sql = "SELECT 1 FROM transactions WHERE transactionNumber = %s LIMIT 1"
    exists = query_mysql(check_sql, DB_CONFIG, (tx.get("transactionNumber"),))

    if exists is None:
        print(f"⚠️ Lỗi kết nối khi kiểm tra giao dịch #{tx.get('transactionNumber')}. Bỏ qua.")
        return False

    if exists:
        print(f"⚠️ Giao dịch #{tx.get('transactionNumber')} đã tồn tại. Bỏ qua.")
        return False

    # Thực hiện INSERT nếu chưa tồn tại
    insert_sql = """
        INSERT IGNORE INTO transactions (
            amount, accountName, receiverName,
            transactionNumber, description, type, status, sl, nameType, created_at
        )
        VALUES (%s, %s, %s, %s, %s, %s, 1, %s, %s, CONVERT_TZ(NOW(), '+00:00', '+07:00'))
    """

    res = execute_mysql(insert_sql, DB_CONFIG, (tx.get("amount"), tx.get("accountName"), tx.get("receiverName"), tx.get("transactionNumber"), tx.get("description"), tx.get("type"), sl, nameType))
    if res:
        print(f"✅ Đã lưu giao dịch #{tx.get('transactionNumber')} thành công.")
        return True
    else:
        print(f"❌ Lỗi khi lưu giao dịch #{tx.get('transactionNumber')}.")
        return False


# DB riêng của Transaction_App (nguồn nạp xu 'hn' thứ hai, độc lập với giao dịch
# ngân hàng ACB ở trên) — khác server với DB_HOST/DB_USER/... trong .env nên khai
# trực tiếp ở đây, theo đúng convention đã dùng cho NAPSUGO_DB_CONFIG trước đó.
TANDOO_DB_CONFIG = {
    "host": "169.58.108.141",
    "port": 3306,
    "user": "root",
    "password": "Hien@123",
    "database": "DB_Tandoo",
}


def process_single_tandoo_transaction(row):
    """Xử lý ĐÚNG 1 dòng Transaction_App (id_app='hn', Status=1): cập nhật Status=2
    TRƯỚC khi nạp (theo yêu cầu — đồng thời đây cũng là bước khoá, nhờ điều kiện
    `AND Status=1` nên 2 lần quét trùng nhau sẽ không cùng nạp 1 dòng), rồi mới gọi
    tandooApp để nạp xu theo numberID. Nạp thất bại -> chuyển Status=3."""
    row_id = row.get("id")
    number_id = row.get("numberID")
    money = row.get("Money") or 0
    sl = calc_hn_sl(money)

    claimed = execute_mysql(
        "UPDATE Transaction_App SET Status=2 WHERE id=%s AND Status=1",
        TANDOO_DB_CONFIG, (row_id,)
    )
    if not claimed:
        print(f"🚨 [Tandoo] DB lỗi khi khoá giao dịch id={row_id} (numberID={number_id}) — bỏ qua lần này.")
        return

    print(f"🚀 [Tandoo] Nạp xu cho numberID={number_id}: Money={money} -> {sl} xu")
    ok = _send_coins_via_tandoo(number_id, sl)
    if ok:
        print(f"✅ [Tandoo] Nạp xu thành công cho numberID={number_id} (id={row_id}), giữ Status=2.")
    else:
        reverted = execute_mysql(
            "UPDATE Transaction_App SET Status=3 WHERE id=%s",
            TANDOO_DB_CONFIG, (row_id,)
        )
        if reverted:
            print(f"❌ [Tandoo] Nạp xu thất bại cho numberID={number_id} (id={row_id}), cập nhật Status=3.")
        else:
            print(f"🚨 [Tandoo] Nạp xu thất bại cho numberID={number_id} (id={row_id}) và KHÔNG cập nhật được Status=3 do lỗi DB — giữ Status=2, CẦN KIỂM TRA THỦ CÔNG.")


def poll_tandoo_transactions():
    """Quét các dòng Transaction_App (id_app='hn', Status=1) rồi nạp xu tuần tự,
    dùng chung 1 thiết bị thật với luồng ACB "hn" (được gọi tuần tự ngay trong
    main_loop, không chạy song song bằng thread nền)."""
    query = "SELECT id, numberID, Money FROM Transaction_App WHERE id_app='hn' AND Status=1"
    rows = query_mysql(query, TANDOO_DB_CONFIG)
    if not rows:
        return
    for row in rows:
        process_single_tandoo_transaction(row)


from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

ITERATION_TIMEOUT = 30  # giây tối đa cho phép mỗi lần lấy giao dịch của 1 tài khoản
# tandooApp.auto_input_id() thao tác trực tiếp trên thiết bị thật qua ADB (nhập ID,
# chờ load, cuộn, xác nhận...), tổng thời gian mỗi lần khoảng vài giây tới ~15s.
HN_POLL_TIMEOUT = 60


def _run_guarded(executor, fn, args=(), timeout=ITERATION_TIMEOUT, label=""):
    """Chạy fn trong executor với timeout cứng. Nếu fn treo (VD: connection MySQL
    chết trong pool khiến cursor.execute() block vô thời hạn, không raise exception
    nào), main_loop sẽ đứng im mãi mãi vì chỉ có phần gọi ACB mới được bọc timeout
    trước đây. Bọc thêm ở đây để 1 chỗ treo không làm chết đứng toàn bộ vòng lặp."""
    future = executor.submit(fn, *args)
    try:
        return future.result(timeout=timeout), executor
    except FutureTimeoutError:
        print(f"⏱️ TIMEOUT sau {timeout}s khi chạy {label} — bỏ qua, tiếp tục vòng lặp.")
        executor.shutdown(wait=False, cancel_futures=True)
        return None, ThreadPoolExecutor(max_workers=1)


def main_loop():
    executor = ThreadPoolExecutor(max_workers=1)
    while True:
        try:
            DB_CONFIG = {
                "host": os.getenv("DB_HOST"),
                "port": int(os.getenv("DB_PORT")),
                "user": os.getenv("DB_USER"),
                "password": os.getenv("DB_PASSWORD"),
                "database": 'Agency28'
            }
            print("🔎 Lấy danh sách tài khoản ngân hàng...")
            accounts, executor = _run_guarded(
                executor, query_mysql, ("select * from AccountBank", DB_CONFIG),
                label="lấy danh sách AccountBank"
            )

            any_rate_limited = False
            if accounts:
                for item in accounts:
                    username = item.get("username")
                    password = item.get("password")
                    account_no = item.get("account_no")

                    print(f"👤 Kiểm tra giao dịch tài khoản: {username}")
                    future = executor.submit(get_acb_transactions, username, password, account_no, 10)
                    try:
                        res = future.result(timeout=HN_POLL_TIMEOUT)
                        print(f"✅ Xong tài khoản: {username}")
                        if isinstance(res, dict) and isinstance(res.get("msg"), dict) and res["msg"].get("_rate_limited"):
                            any_rate_limited = True
                    except FutureTimeoutError:
                        print(f"⏱️ TIMEOUT sau {HN_POLL_TIMEOUT}s khi lấy giao dịch cho {username} — bỏ qua, chuyển sang tài khoản tiếp theo.")
                        # Worker cũ bị bỏ rơi, tạo executor mới để tránh bị kẹt vĩnh viễn
                        executor.shutdown(wait=False, cancel_futures=True)
                        executor = ThreadPoolExecutor(max_workers=1)
                        continue

            print("Kết thúc lọc giao dịch ngân hàng.")

            # Xong ngân hàng thì quét tuần tự các dòng Transaction_App (id_app='hn',
            # Status=1) luôn, không đợi tới lần sleep(10) tiếp theo.
            _, executor = _run_guarded(executor, poll_tandoo_transactions, timeout=HN_POLL_TIMEOUT, label="poll_tandoo_transactions")

            if any_rate_limited:
                print("⏳ Có tài khoản bị rate limit, chạy lại ngay không chờ.\n")
            else:
                print("🕒 Đợi 10 giây trước lần tiếp theo...\n")
                time.sleep(10)  # Lặp lại sau 10 giây

        except Exception as e:
            print(f"❌ Lỗi trong vòng lặp chính: {e}")
            time.sleep(10)  # Chờ trước khi thử lại nếu có lỗi


def run_forever():
    while True:
        try:
            main_loop()  # Gọi vòng lặp của bạn ở đây
        except Exception as e:
            print(f"❌ Script crash với lỗi: {e}. Đang khởi động lại sau 10 giây...")
            time.sleep(10)


if __name__ == "__main__":
    run_forever()
