import uiautomator2 as u2
import adbutils
import time

# App hỗ trợ nhiều ngôn ngữ (đã thấy Tiếng Việt và English trên thiết bị thật),
# nên mỗi bước tra theo danh sách text tương đương giữa các ngôn ngữ.
CONFIRM_ID_TEXTS = ["Xác nhận", "Confirm"]
FINAL_CONFIRM_TEXTS = ["Xác nhận chuyển đổi", "Confirm Exchange"]
POPUP_TITLE_TEXTS = ["Xác nhận thông tin", "Confirm Information"]
SELLER_MENU_TEXTS = ["Người bán tiền xu", "Coin Seller"]
DEVICE_SERIAL = "R9HR802VKTR"


def find_by_texts(d, texts, timeout=0):
    """Tìm phần tử khớp bất kỳ text nào trong `texts` (các ngôn ngữ tương đương)
    bằng MỘT xpath OR duy nhất, thay vì chờ lần lượt từng ngôn ngữ (mỗi lần chờ
    hết `timeout` nếu không khớp) — tránh lãng phí tới N*timeout giây khi app
    đang ở ngôn ngữ không phải phần tử đầu danh sách."""
    conditions = " or ".join(f'@text="{t}"' for t in texts)
    sel = d.xpath(f"//*[{conditions}]")
    found = sel.wait(timeout) if timeout else sel.exists
    return sel.get_last_match() if found else None


def _reset_uiautomator_service(serial=None):
    """Gỡ registration UiAutomationService bị kẹt trên thiết bị (lỗi
    'UiAutomationService ... already registered'), gồm 2 bước:

    1. Kill tiến trình uiautomator2 server cũ nếu còn sống. Server này KHÔNG phải app
       Android thường (nên `am force-stop <package>` vô tác dụng) mà được uiautomator2
       khởi bằng lệnh shell trần `app_process ... com.wetest.uia2.Main` (xem
       core.py::launch_uiautomator trong thư viện uiautomator2).
    2. Toggle setting `accessibility_enabled` 0 -> 1. Riêng bước kill process (thử ở lần
       sửa trước) KHÔNG đủ: khi phiên trước bị kill/crash giữa chừng, đôi khi binder-death
       không được `system_server` xử lý sạch (hay gặp trên máy ảo/cloud phone dùng để farm),
       khiến AccessibilityManagerService vẫn giữ registration cũ dù client đã chết hẳn. Toggle
       accessibility_enabled buộc AccessibilityManagerService reset lại state nội bộ đó."""
    try:
        dev = adbutils.device(serial=serial) if serial else adbutils.device()
        output = dev.shell(["pgrep", "-f", "uia2"])
        pids = [p.strip() for p in output.splitlines() if p.strip().isdigit()]
        for pid in pids:
            dev.shell(["kill", "-9", pid])
        if pids:
            print(f"🔧 Đã kill tiến trình uia2 server cũ (pid: {', '.join(pids)}).")
        else:
            print("⚠️ Không tìm thấy tiến trình uia2 nào đang chạy để kill.")

        dev.shell(["settings", "put", "secure", "accessibility_enabled", "0"])
        time.sleep(1)
        dev.shell(["settings", "put", "secure", "accessibility_enabled", "1"])
        print("🔧 Đã toggle accessibility_enabled để reset AccessibilityManagerService.")
    except Exception as e:
        print(f"⚠️ Không thể reset uiautomator2 server: {e}")


def auto_input_id(target_id, coin_amount, serial=None):
    print("Đang kết nối đến thiết bị...")
    # Kết nối đến thiết bị hiện tại, hoặc đến serial cụ thể nếu được truyền vào.
    # Nếu lỗi "already registered" (UiAutomationService bị kẹt từ phiên trước), reset
    # rồi thử kết nối lại đúng 1 lần trước khi bỏ cuộc.
    d = None
    for attempt in range(2):
        try:
            d = u2.connect(serial) if serial else u2.connect()
            print(f"✅ Đã kết nối: {d.info.get('brand')} {d.info.get('model')}")
            break
        except Exception as e:
            if attempt == 0 and "already registered" in str(e):
                print("⚠️ UiAutomationService bị kẹt (already registered) — đang reset và thử kết nối lại...")
                _reset_uiautomator_service(serial)
                time.sleep(2)
                continue
            print("❌ Lỗi kết nối thiết bị:", e)
            return False
    if d is None:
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
        time.sleep(2.5)  # Chờ load thông tin
    else:
        print("⚠️ Không tìm thấy nút Xác nhận ID (có thể đã bị ẩn hoặc đã bấm rồi). Tiếp tục...")

    print("Đang tìm ô nhập số lượng coin...")

    # d(...).count đếm ngay tại thời điểm gọi, nhưng edit_texts[count-1] tạo 1 selector
    # "instance=count-1" chỉ thực sự được query lại (độc lập) khi set_text() chạy — trên
    # thiết bị này màn hình sau bước Xác nhận ID có thể vẫn đang "nháy" (loading spinner /
    # gọi API kiểm tra đối tác) khiến EditText xuất hiện/biến mất liên tục trong vài trăm
    # ms, nên dù đã wait() thấy tồn tại, set_text() gọi must_wait() lại ngay sau đó vẫn có
    # thể không thấy nữa. Retry cả bước tìm + nhập vài lần (query lại d(...) mới mỗi lần)
    # thay vì tin vào đúng 1 lần chờ. QUAN TRỌNG: set_text() mặc định tự chờ tới 20s
    # (wait_timeout mặc định của uiautomator2) trước khi raise lỗi — nếu không truyền
    # timeout ngắn, mỗi lần thử thất bại sẽ "treo" tới 20s, nhân 5 lần thử = tới 100s.
    # Truyền timeout=1 để mỗi lần thử thất bại nhanh, retry vẫn kịp trong tổng vài giây.
    coin_field_ok = False
    for attempt in range(10):
        edit_texts = d(className="android.widget.EditText")
        count = edit_texts.count
        # Phải có ít nhất 2 ô (ID + số coin). Nếu chỉ thấy 1 ô thì ô coin chưa hiện:
        # lấy "ô cuối" lúc này sẽ ghi đè số coin vào ô ID.
        if count < 2:
            print(f"⚠️ Chưa thấy ô nhập coin (lần {attempt + 1}), chờ thêm...")
            time.sleep(1)
            continue
        try:
            print(f"Đang nhập số lượng coin: {coin_amount}... (lần {attempt + 1})")
            edit_texts[count - 1].set_text(str(coin_amount), timeout=1)
            coin_field_ok = True
            break
        except u2.UiObjectNotFoundError:
            print("⚠️ Ô nhập coin biến mất giữa chừng, thử lại...")
            time.sleep(0.5)

    if coin_field_ok:
        time.sleep(1)

        # Với một số giá trị (VD >= 1000), ô này bật bàn phím kiểu dialer (do
        # webview dùng input type "tel") che mất Coin Account/Confirm Exchange
        # bên dưới -> uiautomator2 coi như các phần tử đó không tồn tại (bị che
        # nên visible-to-user=false). Tap vào nhãn "Transfer to" (không phải nút
        # bấm, nằm cố định phía trên, ngoài vùng bàn phím) để bỏ focus ô nhập mà
        # KHÔNG dùng back (back sẽ điều hướng lùi trang, xem ghi chú bên dưới).
        transfer_to_label = d(text="Transfer to")
        if transfer_to_label.exists:
            transfer_to_label.click()
            time.sleep(0.5)
    else:
        print("❌ Không tìm thấy ô nhập số lượng coin (EditText).")
        return False

    # "Coin Account" không có resource-id, chỉ nhận diện được qua text con rồi
    # bấm vào View cha (mới là phần tử clickable=true) — bấm lại dù đã tích sẵn
    # để đảm bảo chắc chắn đúng tùy chọn "Coin Account" (không phải Trading).
    print("Đang tích chọn 'Coin Account'...")
    coin_account_row = d.xpath('//*[@text="Coin Account"]/..')
    if coin_account_row.exists:
        coin_account_row.click()
        time.sleep(0.5)
        print("✅ Đã tích chọn Coin Account.")

        # App hiện popup xác nhận "Switch to Coin Account?" (nút Cancel/Confirm)
        # ngay sau khi chọn. Scope riêng vào thẻ chứa dialog để không lẫn với nút
        # "Confirm"/"Change" cạnh ô nhập User ID ở ngoài popup. Lưu ý: uiautomator2
        # biến giá trị attribute `class` trong dump XML thành TÊN THẺ khi parse
        # (không phải attribute @class) — nên phải viết `//android.app.AlertDialog`
        # chứ KHÔNG PHẢI `//*[@class="android.app.AlertDialog"]` (viết theo attribute
        # sẽ luôn không khớp, không báo lỗi gì). Class thực tế trên thiết bị (dump
        # hierarchy) là `android.app.AlertDialog`, KHÔNG PHẢI `android.app.Dialog` —
        # xpath cũ dùng nhầm class nên không bao giờ khớp, khiến dialog còn che màn
        # hình mà code vẫn cuộn/bấm tiếp xuống dưới, làm sai lệch toàn bộ các bước sau.
        switch_confirm = d.xpath('//android.app.AlertDialog//*[@text="Confirm"]')
        if switch_confirm.wait(timeout=3):
            switch_confirm.click()
            print("✅ Đã bấm Confirm trên popup 'Switch to Coin Account?'.")
            time.sleep(0.5)
        else:
            print("⚠️ Không thấy popup 'Switch to Coin Account?' (có thể tài khoản đã sẵn ở Coin Account từ trước).")
    else:
        print("⚠️ Không tìm thấy tùy chọn 'Coin Account' trên màn hình.")

    # Chú ý: KHÔNG d.press("back") ở đây để ẩn bàn phím — trong app này back sẽ
    # điều hướng lùi trang (thoát khỏi form) thay vì chỉ ẩn bàn phím.
    print("Đang cuộn xuống để lộ nút 'Xác nhận chuyển đổi'...")
    d.swipe(0.5, 0.75, 0.5, 0.4, duration=0.3)  # tọa độ theo tỷ lệ màn hình
    # time.sleep(1)

    print("Đang tìm nút 'Xác nhận chuyển đổi'...")
    final_confirm_btn = find_by_texts(d, FINAL_CONFIRM_TEXTS, timeout=3)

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
        popup_title = find_by_texts(d, POPUP_TITLE_TEXTS, timeout=3)

        if popup_title is not None:
            print("Đang tìm nút Xác nhận trên popup...")
            popup_confirm = find_by_texts(d, CONFIRM_ID_TEXTS)
            if popup_confirm is not None:
                popup_confirm.click()
                print("✅ Đã bấm Xác nhận trên popup!")
                print("✅ Hoàn tất toàn bộ quy trình!")
                time.sleep(1.5)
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

    auto_input_id("19006958", "1", DEVICE_SERIAL)
