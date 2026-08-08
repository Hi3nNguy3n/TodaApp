import time
import hashlib
import hmac
import base64
import requests

def recharge_diamonds(
    target_account_id: int,
    diamonds_amount: int
) -> bool:
    """
    Gửi yêu cầu nạp xu và trả về True nếu thành công, False nếu thất bại.
    """
    try:
        url="https://api3.wanzhiwangluo.cn/api/rest/agent/open/recharge"
        secret_key="PJ4hTBOsmAr135Bd6WDQ1w=="
        agent_account_id=68686868
        # Lấy timestamp hiện tại
        timestamp = int(time.time() * 1000)

        # Tạo tham số
        params = {
            "agentAccountId": agent_account_id,
            "targetAccountId": target_account_id,
            "diamondsAmount": diamonds_amount,
            "timestamp": timestamp
        }

        # Sắp xếp tham số và tạo chuỗi query
        sorted_params = sorted(params.items())
        query_string = '&'.join(f"{k}={v}" for k, v in sorted_params)

        # Nối khóa bí mật
        string_to_sign = query_string + secret_key

        # Ký HMAC-SHA256 + Base64
        signature = hmac.new(secret_key.encode(), string_to_sign.encode(), hashlib.sha256).digest()
        sign_base64 = base64.b64encode(signature).decode()

        # Gửi request
        headers = {"Content-Type": "application/json"}
        payload = {**params, "sign": sign_base64}

        response = requests.post(url, json=payload, headers=headers)

        # Trích xuất thuộc tính 'success'
        if response.status_code == 200:
            return response.json().get("success", False)
        else:
            return False
    except Exception as e:
        print("Lỗi:", e)
        return False
