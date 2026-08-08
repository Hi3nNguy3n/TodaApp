import mysql.connector
from mysql.connector import pooling, Error
from datetime import datetime
from zoneinfo import ZoneInfo  # Nếu dùng Python 3.9+

# Cấu hình kết nối và connection pool
db_config = {
    'host': '46.250.234.244',
    'port': 3307,
    'database': 'Napsugo24h',
    'user': 'root',
    'password': 'Hien@123'
}

db_pool = pooling.MySQLConnectionPool(
    pool_name="mypool",
    pool_size=5,
    pool_reset_session=True,
    **db_config
)

# Lấy kết nối từ pool
def get_connection():
    return db_pool.get_connection()

# Lấy thời gian hiện tại theo múi giờ Việt Nam
def now_vietnam():
    return datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))

# Thêm giao dịch (tự bỏ qua nếu codeTS đã tồn tại nhờ INSERT IGNORE)
def insert_transaction(user_name, content, money, date, id_type_change, code_ts):
    print(code_ts)
    query = """
        INSERT IGNORE INTO `Transaction_recharge` 
        (`UserName`, `Content`, `Money`, `Date`, `id_type_chage`, `codeTS`) 
        VALUES (%s, %s, %s, %s, %s, %s);
    """
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (user_name, content, money, date, id_type_change, code_ts))
                connection.commit()
                if cursor.rowcount > 0:
                    print("Insert thành công")
                    return True
                else:
                    print("Giao dịch đã tồn tại (codeTS trùng)")
                    return False
    except Error as e:
        print(f"Lỗi khi insert transaction: {e}")
        return False

# Cập nhật tài khoản: tăng số dư
def increment_surplus(user_name, increment_amount):
    query = "UPDATE `Account` SET `surplus` = `surplus` + %s WHERE `UserName` = %s;"
    try:
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (increment_amount, user_name))
                connection.commit()
                return cursor.rowcount > 0
    except Error as e:
        print(f"Lỗi khi cập nhật số dư: {e}")
        return False