import uiautomator2 as u2
import time

def test_wifi_connection():
    ip_address = "192.168.1.98"
    print(f"Đang thử kết nối với thiết bị qua WiFi (IP: {ip_address})...")
    
    try:
        # Kết nối qua WiFi bằng địa chỉ IP
        d = u2.connect(ip_address)
        
        print("\n✅ Kết nối WiFi thành công!")
        print("-" * 30)
        print("Thông tin thiết bị:")
        
        info = d.info
        print(f"- Màn hình đang bật: {info.get('screenOn')}")
        print(f"- Tên thiết bị: {d.device_info.get('brand')} {d.device_info.get('model')}")
        print(f"- Địa chỉ IP kết nối: {ip_address}")
        
        print("-" * 30)
        print("Thử nghiệm điều khiển (vui lòng nhìn vào màn hình điện thoại)...")
        
        d.screen_on()
        time.sleep(1)
        
        # Nhấn nút Home để về màn hình chính
        d.press("home")
        print("✅ Đã gửi lệnh nhấn nút 'Home' qua WiFi.")
        
    except Exception as e:
        print("\n❌ Lỗi kết nối qua WiFi:")
        print(e)
        print("\n💡 Gợi ý:")
        print("1. Đảm bảo điện thoại và máy tính cùng kết nối chung một mạng WiFi.")
        print(f"2. Đảm bảo địa chỉ IP {ip_address} vẫn chính xác.")

if __name__ == "__main__":
    test_wifi_connection()
