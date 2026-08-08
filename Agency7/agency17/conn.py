# db.py - sử dụng biến môi trường

import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv
import os

# Load biến môi trường từ file .env
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "database": "Agency17"
}

def query_mysql(query, DB_CONFIG=DB_CONFIG, params=None):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params if params else ())
        data = cursor.fetchall()
        cursor.close()
        return data
    except Error as e:
        print("⚠️ Lỗi truy vấn:", e)
        return None
    finally:
        if 'conn' in locals() and conn.is_connected():
            conn.close()

def execute_mysql(query, DB_CONFIG=DB_CONFIG, params=None):
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()
        cursor.execute(query, params if params else ())
        conn.commit()
        # Dựa vào rowcount thay vì chỉ "không lỗi" — INSERT IGNORE/UPDATE ... WHERE
        # không khớp dòng nào (VD: duplicate key bị âm thầm bỏ qua) không raise Error,
        # nên phải check rowcount thì các chỗ dùng để chống trùng/khoá giao dịch mới
        # đáng tin cậy khi có 2 lệnh gọi đua nhau cho cùng 1 giao dịch.
        result = cursor.rowcount > 0
        cursor.close()
        return result
    except Error as e:
        print("⚠️ Lỗi thực thi:", e)
        return False
    finally:
        if 'conn' in locals() and conn.is_connected():
            conn.close()
