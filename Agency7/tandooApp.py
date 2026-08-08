import uiautomator2 as u2
import time

# App hỗ trợ nhiều ngôn ngữ (đã thấy Tiếng Việt và English trên thiết bị thật),
# nên mỗi bước tra theo danh sách text tương đương giữa các ngôn ngữ.
CONFIRM_ID_TEXTS = ["Xác nhận", "Confirm"]
FINAL_CONFIRM_TEXTS = ["Xác nhận chuyển đổi", "Confirm Exchange"]
POPUP_TITLE_TEXTS = ["Xác nhận thông tin", "Confirm Information"]
SELLER_MENU_TEXTS = ["Người bán tiền xu", "Coin Seller"]
DEVICE_SERIAL = "52003519b2d3b457"


def find_by_texts(d, texts):
    for text in texts:
        obj = d(text=text)
        if obj.exists:
            return obj
    return None


def auto_input_id(target_id, coin_amount, serial=None):
    print("Đang kết nối đến thiết bị...")
    # Kết nối đến thiết bị hiện tại, hoặc đến serial cụ thể nếu được truyền vào
    try:
        d = u2.connect(serial) if serial else u2.connect()
        print(f"✅ Đã kết nối: {d.info.get('brand')} {d.info.get('model')}")
    except Exception as e:
        print("❌ Lỗi kết nối thiết bị:", e)
        return False

    print("Đang tìm ô nhập ID...")
    # Cách 1: Tìm theo hint text (chỉ áp dụng khi app đang ở Tiếng Việt)
    input_field = d(text="Vui lòng nhập ID đối tác")

    # Cách 2: Nếu không tìm thấy bằng text, sẽ lấy ô nhập liệu (EditText) đầu tiên trên màn hình
    if not input_field.exists:
        input_field = d(className="android.widget.EditText")[0]

    if input_field.exists:
        print(f"Đang nhập ID: {target_id}...")
        # Sử dụng set_text để nhập liệu trực tiếp
        input_field.set_text(target_id)
        time.sleep(1)  # Chờ 1 chút để app nhận dữ liệu
    else:
        print("❌ Không tìm thấy ô nhập ID trên màn hình. Hãy đảm bảo bạn đang mở đúng màn hình.")
        return False

    print("Đang tìm nút Xác nhận ID...")
    confirm_btn = find_by_texts(d, CONFIRM_ID_TEXTS)

    if confirm_btn is not None:
        print("Đang bấm nút Xác nhận ID...")
        confirm_btn.click()
        time.sleep(1.5)  # Chờ load thông tin
    else:
        print("⚠️ Không tìm thấy nút Xác nhận ID (có thể đã bị ẩn hoặc đã bấm rồi). Tiếp tục...")

    print("Đang tìm ô nhập số lượng coin...")
    edit_texts = d(className="android.widget.EditText")

    if edit_texts.count > 0:
        # Dùng ô EditText nằm cuối cùng trên màn hình để luôn chắc chắn trúng ô nhập coin
        coin_field = edit_texts[edit_texts.count - 1]
        print(f"Đang nhập số lượng coin: {coin_amount}...")
        coin_field.set_text(str(coin_amount))
        time.sleep(1)
    else:
        print("❌ Không tìm thấy ô nhập số lượng coin (EditText).")
        return False

    # Chú ý: KHÔNG d.press("back") ở đây để ẩn bàn phím — trong app này back sẽ
    # điều hướng lùi trang (thoát khỏi form) thay vì chỉ ẩn bàn phím.
    print("Đang cuộn xuống để lộ nút 'Xác nhận chuyển đổi'...")
    d.swipe(540, 1700, 540, 900, duration=0.3)
    # time.sleep(1)

    print("Đang tìm nút 'Xác nhận chuyển đổi'...")
    final_confirm_btn = None
    for text in FINAL_CONFIRM_TEXTS:
        candidate = d(text=text)
        if candidate.wait(timeout=3):
            final_confirm_btn = candidate
            break

    if final_confirm_btn is not None:
        # Kiểm tra xem nút có bị vô hiệu hóa (disable) không
        if not final_confirm_btn.info.get("enabled"):
            print("⚠️ Nút bị mờ (Disable) -> ID không tồn tại hoặc không hợp lệ!")
            print("Đang quay lại màn hình trước (Back)...")
            d.press("back")
            time.sleep(1.5)  # Chờ chuyển màn hình

            print("Đang tìm và bấm vào 'Người bán tiền xu'...")
            seller_btn = find_by_texts(d, SELLER_MENU_TEXTS)
            if seller_btn is not None:
                seller_btn.click()
                print("✅ Đã bấm vào mục Người bán tiền xu.")
            else:
                print("❌ Không tìm thấy mục Người bán tiền xu ở màn hình trước.")
            return False  # Kết thúc kịch bản vì ID lỗi

        print("Đang bấm nút Xác nhận chuyển đổi...")
        final_confirm_btn.click()

        # Kiểm tra xem popup "Xác nhận thông tin" có hiện lên không
        print("Đang chờ popup 'Xác nhận thông tin'...")
        popup_title = None
        for text in POPUP_TITLE_TEXTS:
            candidate = d(text=text)
            if candidate.wait(timeout=3):
                popup_title = candidate
                break

        if popup_title is not None:
            print("Đang tìm nút Xác nhận trên popup...")
            popup_confirm = find_by_texts(d, CONFIRM_ID_TEXTS)
            if popup_confirm is not None:
                popup_confirm.click()
                print("✅ Đã bấm Xác nhận trên popup!")
                print("✅ Hoàn tất toàn bộ quy trình!")
                time.sleep(1)
                return True
            else:
                print("⚠️ Có popup nhưng không tìm thấy nút Xác nhận trên popup.")
                return False
        else:
            print("⚠️ KHÔNG HIỆN POPUP -> Có thể ID không tồn tại hoặc lỗi!")
            print("Đang quay lại màn hình trước (Back)...")
            d.press("back")
            time.sleep(1.5)  # Chờ chuyển màn hình

            print("Đang tìm và bấm vào 'Người bán tiền xu'...")
            seller_btn = find_by_texts(d, SELLER_MENU_TEXTS)
            if seller_btn is not None:
                seller_btn.click()
                print("✅ Đã bấm vào mục Người bán tiền xu.")
            else:
                print("❌ Không tìm thấy mục Người bán tiền xu ở màn hình trước.")
            return False
    else:
        print("❌ Không tìm thấy nút Xác nhận chuyển đổi.")
        return False


if __name__ == "__main__":

    auto_input_id("23643078", "1", DEVICE_SERIAL)
