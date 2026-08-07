import uiautomator2 as u2
import time

def test_connection():
    print("Đang thử kết nối với thiết bị qua USB...")
    try:
        # u2.connect() mặc định sẽ tìm thiết bị đầu tiên cắm qua USB
        d = u2.connect()
        
        print("\n✅ Kết nối thành công!")
        print("-" * 30)
        print("Thông tin thiết bị:")
        
        info = d.info
        print(f"- Màn hình đang bật: {info.get('screenOn')}")
        print(f"- Kích thước màn hình: {info.get('displayWidth')}x{info.get('displayHeight')}")
        print(f"- Tên thiết bị: {d.device_info.get('brand')} {d.device_info.get('model')}")
        
        print("-" * 30)
        print("Thử nghiệm điều khiển (vui lòng nhìn vào màn hình điện thoại)...")
        
        # Đảm bảo màn hình đang sáng
        d.screen_on()
        time.sleep(1)
        
        # Nhấn nút Home để về màn hình chính
        d.press("home")
        print("✅ Đã gửi lệnh nhấn nút 'Home'.")
        
    except Exception as e:
        print("\n❌ Lỗi kết nối hoặc điều khiển:")
        print(e)
        print("\n💡 Gợi ý khắc phục:")
        print("1. Đảm bảo điện thoại đã cắm cáp USB và chọn chế độ truyền file/MTP.")
        print("2. Đảm bảo đã bật 'USB Debugging' (Gỡ lỗi USB) trong Developer Options.")
        print("3. Kiểm tra điện thoại xem có bảng hỏi 'Allow USB debugging?' không, nếu có hãy nhấn OK/Cho phép.")
        print("4. Mở terminal và chạy lệnh `adb devices` xem có thiết bị nào hiện lên không.")
        print("5. Đảm bảo đã chạy lệnh cài uiautomator2: `python -m uiautomator2 init`")

if __name__ == "__main__":
    test_connection()
