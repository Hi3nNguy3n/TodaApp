# db.py - sử dụng biến môi trường

import mysql.connector
from mysql.connector import Error, pooling
from dotenv import load_dotenv
import os
import time

# Load biến môi trường từ file .env
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": "Agency7",
    "connect_timeout": 60
}

# Tạo Connection Pool toàn cục
try:
    db_pool = mysql.connector.pooling.MySQLConnectionPool(
        pool_name="mypool",
        pool_size=10,  # Số lượng kết nối tối đa trong pool
        pool_reset_session=True, # Reset trạng thái connection khi trả về pool
        **DB_CONFIG
    )
    print("✅ Đã khởi tạo Connection Pool thành công.")
except Error as e:
    print(f"❌ Lỗi khi khởi tạo Connection Pool: {e}")
    db_pool = None

def get_connection(config=None):
    """Lấy kết nối. Nếu có `config` riêng (khác database mặc định của pool) thì
    kết nối trực tiếp bằng config đó; nếu không thì lấy từ pool, và nếu pool lỗi
    thì fallback kết nối trực tiếp bằng DB_CONFIG mặc định."""
    if config:
        try:
            return mysql.connector.connect(**config)
        except Error as e:
            print(f"⚠️ Lỗi kết nối trực tiếp tới database '{config.get('database')}': {e}")
            return None
    if db_pool:
        try:
            return db_pool.get_connection()
        except Error as e:
            print(f"⚠️ Không thể lấy kết nối từ pool (có thể pool đã đầy hoặc lỗi mạng): {e}")
            # Tùy chọn: Có thể thử kết nối trực tiếp nếu pool lỗi, hoặc trả về None
            # return mysql.connector.connect(**DB_CONFIG)
            return None
    else:
        # Fallback nếu pool chưa được khởi tạo
        try:
            return mysql.connector.connect(**DB_CONFIG)
        except Error as e:
             print(f"⚠️ Lỗi kết nối trực tiếp (fallback): {e}")
             return None

def query_mysql(query, CONFIG=None, params=None): # CONFIG khác None -> kết nối riêng tới database đó thay vì dùng pool mặc định
    # retries=5/delay=5s (~20s) thay vì 3/5s (~10s) trước đây: đủ persistent để tự
    # vượt qua mất kết nối DB thoáng qua, nhưng vẫn nằm trong ngân sách timeout của
    # _run_guarded ở getTransaction.py (ITERATION_TIMEOUT=30s, HN_POLL_TIMEOUT=60s)
    # để không bị timeout cắt ngang giữa chừng.
    retries = 5
    delay = 5
    for attempt in range(retries):
        conn = None
        cursor = None
        try:
            conn = get_connection(CONFIG)
            if conn is None:
                 raise Error("Failed to get connection")
            conn.ping(reconnect=True, attempts=1, delay=0)  # phát hiện/loại connection chết trong pool trước khi dùng

            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params if params else ())
            data = cursor.fetchall()
            return data
        except Error as e:
            print(f"⚠️ Lỗi truy vấn (Lần {attempt+1}/{retries}):", e)
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                return None
        finally:
            if cursor:
                cursor.close()
            if conn and conn.is_connected():
                conn.close() # Trả kết nối về pool

def execute_mysql(query, CONFIG=None, params=None): # CONFIG khác None -> kết nối riêng tới database đó thay vì dùng pool mặc định
    # Xem ghi chú retries/delay ở query_mysql.
    retries = 5
    delay = 5
    for attempt in range(retries):
        conn = None
        cursor = None
        try:
            conn = get_connection(CONFIG)
            if conn is None:
                raise Error("Failed to get connection")
            conn.ping(reconnect=True, attempts=1, delay=0)  # phát hiện/loại connection chết trong pool trước khi dùng

            cursor = conn.cursor()
            cursor.execute(query, params if params else ())
            conn.commit()
            # Dựa vào rowcount thay vì chỉ "không lỗi": INSERT IGNORE/UPDATE ... WHERE
            # không khớp dòng nào (VD: duplicate key bị âm thầm bỏ qua) sẽ không raise
            # Error, nên phải check rowcount mới biết THỰC SỰ có ghi/đổi gì hay không —
            # nếu không, các chỗ dùng execute_mysql để chống trùng/khoá giao dịch (claim
            # status) sẽ bị vô hiệu khi có 2 lệnh gọi đua nhau cho cùng 1 giao dịch.
            return cursor.rowcount > 0
        except Error as e:
            print(f"⚠️ Lỗi thực thi (Lần {attempt+1}/{retries}):", e)
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                return False
        finally:
             if cursor:
                cursor.close()
             if conn and conn.is_connected():
                conn.close() # Trả kết nối về pool
