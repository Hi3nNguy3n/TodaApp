"""Tra nhanh trạng thái các transactionNumber trong Transaction_App / Transaction_recharge
(DB_Tandoo), để khỏi phải tự viết query tay mỗi lần thấy log 'đã tồn tại. Bỏ qua.'.

Chạy: python check_tx.py <id1> <id2> ...
"""
import sys

from conn import query_mysql

TANDOO_DB_CONFIG = {
    "host": "169.58.108.141",
    "port": 3306,
    "user": "root",
    "password": "Hien@123",
    "database": "DB_Tandoo",
}

STATUS_LABELS = {
    1: "Chờ xử lý",
    2: "Đang nạp",
    3: "Nạp thất bại",
    6: "Đã nạp (thành công)",
    7: "Nạp thất bại (ACB)",
}


def main():
    ids = sys.argv[1:]
    if not ids:
        print("Dùng: python check_tx.py <transactionNumber1> <transactionNumber2> ...")
        return

    placeholders = ", ".join(["%s"] * len(ids))
    found = set()

    print("=== Transaction_App (luồng 'hn') ===")
    rows = query_mysql(
        f"SELECT id, numberID, Money, time, Status FROM Transaction_App WHERE id IN ({placeholders})",
        TANDOO_DB_CONFIG, tuple(ids),
    )
    for r in rows or []:
        found.add(str(r["id"]))
        status_text = STATUS_LABELS.get(r["Status"], str(r["Status"]))
        print(f"#{r['id']}  numberID={r['numberID']}  Money={r['Money']}  Status={r['Status']} ({status_text})  time={r['time']}")

    print("=== Transaction_recharge (luồng 'chuyen khoan') ===")
    rows2 = query_mysql(
        f"SELECT UserName, Content, Money, Date, codeTS FROM Transaction_recharge WHERE codeTS IN ({placeholders})",
        TANDOO_DB_CONFIG, tuple(ids),
    )
    for r in rows2 or []:
        found.add(str(r["codeTS"]))
        print(f"#{r['codeTS']}  UserName={r['UserName']}  Money={r['Money']}  Date={r['Date']}")

    missing = [i for i in ids if i not in found]
    if missing:
        print("=== KHÔNG tìm thấy ở cả 2 bảng (không phải trùng hợp lệ, cần kiểm tra) ===")
        for i in missing:
            print(f"#{i}")
    else:
        print(f"=== Tất cả {len(ids)} ID đều đã có sẵn trong DB — 'đã tồn tại' là đúng, không phải bug. ===")


if __name__ == "__main__":
    main()
