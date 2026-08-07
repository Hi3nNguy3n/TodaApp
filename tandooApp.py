import uiautomator2 as u2
import time

def auto_input_id():
    print("Đang kết nối đến thiết bị...")
    # Kết nối đến thiết bị hiện tại (ưu tiên thiết bị duy nhất đang kết nối)
    try:
        d = u2.connect()
        print(f"✅ Đã kết nối: {d.info.get('brand')} {d.info.get('model')}")
    except Exception as e:
        print("❌ Lỗi kết nối thiết bị:", e)
        return
        
    target_id = "23643078"
    
    print("Đang tìm ô nhập ID...")
    # Cách 1: Tìm theo hint text
    input_field = d(text="Vui lòng nhập ID đối tác")
    
    # Cách 2: Nếu không tìm thấy bằng text, sẽ lấy ô nhập liệu (EditText) đầu tiên trên màn hình
    if not input_field.exists:
        input_field = d(className="android.widget.EditText")[0]
        
    if input_field.exists:
        print(f"Đang nhập ID: {target_id}...")
        # Sử dụng set_text để nhập liệu trực tiếp
        input_field.set_text(target_id)
        time.sleep(1) # Chờ 1 chút để app nhận dữ liệu
    else:
        print("❌ Không tìm thấy ô nhập ID trên màn hình. Hãy đảm bảo bạn đang mở đúng màn hình.")
        return

    print("Đang tìm nút Xác nhận ID...")
    # Tìm nút có chữ "Xác nhận" (lưu ý chữ cái viết hoa/thường)
    confirm_btn = d(text="Xác nhận")
    
    if confirm_btn.exists:
        print("Đang bấm nút Xác nhận ID...")
        confirm_btn.click()
        time.sleep(1) # Chờ load thông tin
    else:
        print("⚠️ Không tìm thấy nút Xác nhận ID (có thể đã bị ẩn hoặc đã bấm rồi). Tiếp tục...")
        
    print("Đang tìm ô nhập số lượng coin...")
    edit_texts = d(className="android.widget.EditText")
    
    if edit_texts.count > 0:
        # Dùng ô EditText nằm cuối cùng trên màn hình để luôn chắc chắn trúng ô nhập coin
        coin_field = edit_texts[edit_texts.count - 1]
        print("Đang nhập số lượng coin: 1...")
        coin_field.set_text("1")
        time.sleep(1)
        # print("Đang ẩn bàn phím...")
        # d.press("back") # Ẩn bàn phím để tránh che nút
        # time.sleep(1)
    else:
        print("❌ Không tìm thấy ô nhập số lượng coin (EditText).")
        return
        
    print("Đang tìm nút 'Xác nhận chuyển đổi'...")
    final_confirm_btn = d(textContains="Xác nhận chuyển đổi")
    if final_confirm_btn.wait(timeout=3):
        # Kiểm tra xem nút có bị vô hiệu hóa (disable) không
        if not final_confirm_btn.info.get("enabled"):
            print("⚠️ Nút bị mờ (Disable) -> ID không tồn tại hoặc không hợp lệ!")
            print("Đang quay lại màn hình trước (Back)...")
            d.press("back")
            time.sleep(1.5) # Chờ chuyển màn hình
            
            print("Đang tìm và bấm vào 'Người bán tiền xu'...")
            # Tìm chữ chứa "Người bán" (không phân biệt hoa/thường để tránh lỗi gõ sai)
            seller_btn = d(textContains="Người bán tiền xu")
            if seller_btn.exists:
                seller_btn.click()
                print("✅ Đã bấm vào mục Người bán tiền xu.")
            else:
                print("❌ Không tìm thấy mục Người bán tiền xu ở màn hình trước.")
            return # Kết thúc kịch bản vì ID lỗi
            
        print("Đang bấm nút Xác nhận chuyển đổi...")
        final_confirm_btn.click()
        
        # Kiểm tra xem popup "Xác nhận thông tin" có hiện lên không
        print("Đang chờ popup 'Xác nhận thông tin'...")
        popup_title = d(textContains="Xác nhận thông tin")
        
        if popup_title.wait(timeout=3):
            print("Đang tìm nút Xác nhận trên popup...")
            popup_confirm = d(text="Xác nhận")
            # Vì có 2 nút Xác nhận trên màn hình (1 nút của ID, 1 nút của popup)
            # Ta lấy nút cuối cùng (nút của popup thường được vẽ sau)
            if popup_confirm.count > 1:
                popup_confirm[popup_confirm.count - 1].click()
            elif popup_confirm.exists:
                popup_confirm.click()
            print("✅ Đã bấm Xác nhận trên popup!")
            print("✅ Hoàn tất toàn bộ quy trình!")
        else:
            print("⚠️ KHÔNG HIỆN POPUP -> Có thể ID không tồn tại hoặc lỗi!")
            print("Đang quay lại màn hình trước (Back)...")
            d.press("back")
            time.sleep(1.5) # Chờ chuyển màn hình
            
            print("Đang tìm và bấm vào 'Người bán tiền xu'...")
            seller_btn = d(textContains="Người bán tiền xu")
            if seller_btn.exists:
                seller_btn.click()
                print("✅ Đã bấm vào mục Người bán tiền xu.")
            else:
                print("❌ Không tìm thấy mục Người bán tiền xu ở màn hình trước.")
    else:
        print("❌ Không tìm thấy nút Xác nhận chuyển đổi.")

if __name__ == "__main__":
    auto_input_id()
