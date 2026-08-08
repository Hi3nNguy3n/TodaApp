"""Logic nghiệp vụ riêng của Agency17, port nguyên từ Agency17_napsugo24h/getTransaction.py
để dùng chung 1 vòng lặp gọi ACB với Agency7 (tránh rate-limit do 2 process cùng poll
1 tài khoản ngân hàng)."""

import os
import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from .conn import execute_mysql, query_mysql
from .napAPP import increment_surplus, insert_transaction
from .timo import run_transfer

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT")) if os.getenv("DB_PORT") else None,
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": "Agency17"
}


def save_transaction(tx, sl=0, nameType=""):
    check_sql = "SELECT 1 FROM transactions WHERE transactionNumber = %s LIMIT 1"
    exists = query_mysql(check_sql, DB_CONFIG, (tx.get("transactionNumber"),))

    if exists:
        print(f"⚠️ [Agency17] Giao dịch #{tx.get('transactionNumber')} đã tồn tại. Bỏ qua.")
        return False

    insert_sql = """
        INSERT INTO transactions (
            amount, accountName, receiverName,
            transactionNumber, description, type, status, sl, nameType
        )
        VALUES (%s, %s, %s, %s, %s, %s, 1, %s, %s)
    """

    res = execute_mysql(insert_sql, DB_CONFIG, (
        tx.get("amount"), tx.get("accountName"), tx.get("receiverName"),
        tx.get("transactionNumber"), tx.get("description"), tx.get("type"),
        sl, nameType
    ))
    if res:
        print(f"✅ [Agency17] Đã lưu giao dịch #{tx.get('transactionNumber')} thành công.")
        return True
    else:
        print(f"❌ [Agency17] Lỗi khi lưu giao dịch #{tx.get('transactionNumber')}.")
        return False


def save_recharge(tx, userId, sl=0, nameType=""):
    check_sql = "SELECT 1 FROM history_recharge WHERE id = %s LIMIT 1"
    exists = query_mysql(check_sql, DB_CONFIG, (tx.get("transactionNumber"),))

    if exists:
        print(f"⚠️ [Agency17] Giao dịch #{tx.get('transactionNumber')} đã tồn tại. Bỏ qua.")
        return False

    insert_sql = """
        INSERT INTO history_recharge (id,
            amout, dateRecharge,des
        )
        VALUES (%s, %s, CONVERT_TZ(NOW(), '+00:00', '+07:00'), %s)
    """

    res = execute_mysql(insert_sql, DB_CONFIG, (
        tx.get("transactionNumber"), tx.get("amount"), tx.get("description")
    ))
    if res:
        print(f"✅ [Agency17] Đã lưu giao dịch #{tx.get('transactionNumber')} thành công.")
        query_up = "UPDATE AccountBank set AmountMoney = AmountMoney + %s WHERE username = %s"
        resul = execute_mysql(query_up, DB_CONFIG, (tx.get("amount"), userId))
        if resul:
            return True
    else:
        print(f"❌ [Agency17] Lỗi khi lưu giao dịch #{tx.get('transactionNumber')}.")
        return False


def handle_tm(tx, match_tm):
    """Pattern `tm <id>`: nạp coin qua timo.py theo giá cấu hình trong APP."""
    query = "SELECT price FROM APP WHERE id=%s"
    app_id = match_tm.group().split(" ")[0]
    rel = query_mysql(query, DB_CONFIG, (app_id,))

    if rel and rel[0].get("price") is not None:
        sl = round(tx["amount"] * rel[0].get("price"))
        tx["sm_code"] = match_tm.group()
        if save_transaction(tx, sl=sl, nameType=app_id):
            run_transfer(str(match_tm.group(1)), sl)
    else:
        print(f"⚠️ [Agency17] Price not found or app not found for id: {app_id}")


def handle_chuyen_tien_agency17(tx, code):
    """Case CODE == 'Agency17' của pattern `chuyen tien <CODE>`: giữ nguyên 2 side-effect
    gốc của Agency17 (save_recharge vào AccountBank theo username, và ghi nhận sang
    Napsugo24h qua napAPP.increment_surplus/insert_transaction).

    `code` = match.group(1) thô (chưa capitalize), y hệt cách Agency17_napsugo24h/getTransaction.py
    dùng match_chuyen_tien/match_chuyen_khoan trên cùng 1 regex match."""
    tx["sm_code"] = "chuyen tien " + code
    save_recharge(tx, code.capitalize())

    if insert_transaction(
        code,
        f"chuyen-{code}",
        tx["amount"],
        datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")),
        "1",
        tx.get("transactionNumber")
    ):
        print("✅ [Agency17] Insert Napsugo24h thành công")
        if increment_surplus(code, tx["amount"]):
            print("✅ [Agency17] Cập nhật surplus Napsugo24h thành công")
    else:
        print("❌ [Agency17] Thêm giao dịch Napsugo24h thất bại")


MAX_NAPSUGO_RETRY = 5  # sau ngần này lần fail liên tục thì đánh dấu Status=3 (failed) để dừng retry vô hạn


def process_single_napsugo_transaction(tx, NAPSUGO_DB_CONFIG):
    row_id = tx.get("id")
    number_id = tx.get("numberID")
    money = tx.get("Money")
    fail_count = tx.get("FailCount") or 0

    price_query = "SELECT price FROM APP WHERE id=%s"
    price_res = query_mysql(price_query, DB_CONFIG, ('tm',))

    if price_res and price_res[0].get("price") is not None:
        price = price_res[0].get("price")
        xu = round(money * price)

        print(f"🚀 [Agency17] Processing Napsugo24h: ID {number_id}, Money {money}, Xu {xu}")

        # Khoá giao dịch (Status=1 -> 4) TRƯỚC khi chuyển tiền. Nếu DB lỗi/hết dung
        # lượng ngay ở bước này thì KHÔNG được nạp, tránh trường hợp chuyển xong
        # nhưng không ghi lại được -> vòng poll sau đọc lại Status=1 -> nạp trùng.
        claimed = execute_mysql(
            "UPDATE Transaction_App SET Status = 4 WHERE id = %s AND Status = 1",
            NAPSUGO_DB_CONFIG, (row_id,)
        )
        if not claimed:
            print(f"🚨 [Agency17] DB lỗi khi khoá giao dịch id={row_id} (numberID={number_id}) — KHÔNG nạp lần này để tránh nạp trùng.")
            return

        if run_transfer(str(number_id), xu):
            # Dùng id (unique) thay vì numberID (KHÔNG unique — 1 numberID có thể có
            # nhiều dòng Transaction_App) để tránh đánh dấu nhầm Status=2 cho các giao
            # dịch khác của cùng numberID mà chưa hề được chuyển tiền.
            updated = execute_mysql(
                "UPDATE Transaction_App SET Status = 2 WHERE id = %s",
                NAPSUGO_DB_CONFIG, (row_id,)
            )
            if updated:
                print(f"✅ [Agency17] Updated Napsugo24h transaction {number_id} to Status 2")
            else:
                print(f"🚨 [Agency17] CẢNH BÁO: đã chuyển tiền THÀNH CÔNG cho numberID={number_id} nhưng KHÔNG cập nhật được Status=2 do lỗi DB. Giữ Status=4 (không tự nạp lại), CẦN KIỂM TRA THỦ CÔNG.")
        else:
            new_fail_count = fail_count + 1
            print(f"❌ [Agency17] Failed to transfer for Napsugo24h transaction {number_id} (lần {new_fail_count}/{MAX_NAPSUGO_RETRY})")
            if new_fail_count >= MAX_NAPSUGO_RETRY:
                reverted = execute_mysql(
                    "UPDATE Transaction_App SET FailCount = %s, Status = 3 WHERE id = %s",
                    NAPSUGO_DB_CONFIG, (new_fail_count, row_id)
                )
                if reverted:
                    print(f"🛑 [Agency17] Transaction id={row_id} (numberID={number_id}) fail {new_fail_count} lần liên tiếp -> Status=3, dừng retry, cần xem tay.")
                else:
                    print(f"🚨 [Agency17] Không cập nhật được Status=3 cho id={row_id} do lỗi DB — giữ Status=4, CẦN KIỂM TRA THỦ CÔNG.")
            else:
                reverted = execute_mysql(
                    "UPDATE Transaction_App SET FailCount = %s, Status = 1 WHERE id = %s",
                    NAPSUGO_DB_CONFIG, (new_fail_count, row_id)
                )
                if not reverted:
                    print(f"🚨 [Agency17] Không revert được Status=1 cho id={row_id} do lỗi DB — giữ Status=4, sẽ không tự retry, CẦN KIỂM TRA THỦ CÔNG.")
    else:
        print("⚠️ [Agency17] Could not find price for app 'tm' in Agency17")


def process_napsugo_transactions():
    NAPSUGO_DB_CONFIG = {
        "host": "46.250.234.244",
        "port": 3307,
        "user": "root",
        "password": "Hien@123",
        "database": "Napsugo24h"
    }

    query = "SELECT ta.id, ta.numberID, ta.Money, ta.FailCount FROM Transaction_App ta WHERE ta.id_app ='tm' AND ta.Status = 1"
    transactions = query_mysql(query, NAPSUGO_DB_CONFIG)

    if transactions:
        print(f"🔍 [Agency17] Found {len(transactions)} pending transactions in Napsugo24h")
        # Xử lý tuần tự trong vòng for này (không dùng ThreadPoolExecutor) để không dội
        # nhiều lệnh chuyển tiền Timo cùng lúc; run_transfer() còn tự khoá thêm bằng
        # _RUN_TRANSFER_LOCK (xem timo.py) để an toàn cả với luồng "tm" từ ACB polling
        # đang chạy song song ở thread khác.
        for tx in transactions:
            process_single_napsugo_transaction(tx, NAPSUGO_DB_CONFIG)


NAPSUGO_POLL_INTERVAL = 10  # giây giữa các lần quét — độc lập với vòng lấy giao dịch ACB
_napsugo_thread_started = False


def _napsugo_background_loop():
    while True:
        try:
            process_napsugo_transactions()
        except Exception as e:
            print(f"❌ [Agency17] Lỗi trong vòng lặp nền Napsugo24h: {e}")
        time.sleep(NAPSUGO_POLL_INTERVAL)


def start_napsugo_background_loop():
    """Chạy process_napsugo_transactions() trên 1 thread nền riêng, chu kỳ cố định
    NAPSUGO_POLL_INTERVAL — tách khỏi vòng lấy giao dịch ACB của Agency7 (main_loop).
    Vòng ACB giờ có thể mất rất lâu (tới SG_POLL_TIMEOUT ~800s) khi có giao dịch 'sg'
    cần Sugo retry nhiều lần; nếu Napsugo24h chạy tuần tự phía sau nó như trước sẽ bị
    "đói" theo. run_transfer() (dùng chung bởi cả luồng "tm" của ACB polling và luồng
    này) đã tự khoá qua _RUN_TRANSFER_LOCK nên chạy song song vẫn an toàn.
    An toàn khi gọi nhiều lần: chỉ thread đầu tiên thực sự được khởi động."""
    global _napsugo_thread_started
    if _napsugo_thread_started:
        return
    _napsugo_thread_started = True
    threading.Thread(target=_napsugo_background_loop, daemon=True, name="napsugo24h-poll").start()
    print("🧵 [Agency17] Đã khởi động thread nền quét Napsugo24h (độc lập với vòng ACB).")
