import requests
import json
import base64
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
import time
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
def rsa_encrypt(plain_text: str, public_key: str) -> str:
    # Load public key
    public_key = serialization.load_pem_public_key(public_key.encode('utf-8'))
    
    # Encrypt
    encrypted = public_key.encrypt(
        plain_text.encode('utf-8'),
        padding.PKCS1v15()
    )
    
    return base64.b64encode(encrypted).decode('utf-8')


def send_request( uid,target_id, num):
    event_time=int(time.time())
    req_data = {
        "uid": uid,
        "target_id": int(target_id),
        "num": int(num),
        "event_time": event_time
    }
    public_key = """
-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAyhAtvZ5lFhVm1KxB03ah
oUrGrn96vr24m8Ks0oHCE+LPwQnj2Nu0Skz8/SqljwFAAmsLnbYtSRmGOpB9vlCQ
rUAeNpoSEKTkyaWgeEASJkfU+KvVrmi2Ic0+b4YyZwsyNpifKR/rWs/uX2ydczzQ
UByGfVsiIJ16joZXYGz1aLnhHaJBI4h6HiJQwkj/3QSnP9YBAAklOJE3j3xQHtfl
p0ONXSkQ61emb1q8i5rf5ou3V1vqplkfiVxNwijmsMeDwhK3e+P3K57Ieyb9aUYX
s0IXN4KA4n6IfwquFaDNA9N30w9m8kEzTOAzRYjg3YQRoBySTBiMbJps0IqVMnTc
PQIDAQAB
-----END PUBLIC KEY-----
"""
    json_data = json.dumps(req_data)
    print("json_data: ", json_data)
    encrypted_data = rsa_encrypt(json_data, public_key)
    
    payload = {
        "message": encrypted_data,
        "uid": uid
    }
    
    url = "https://service.isuperlive.com/api/v1/guild/merchant/coin/transfer"
    response = requests.post(url, json=payload, verify=False)

    if response.status_code == 200:
        # print("Yêu cầu thành công:")
        print(response.json())
        return response.json()['error_msg']
    else:
   
        return response.status_code

# if __name__ == "__main__":
#     uid = 1132548
#     target_id = 1032577 
#     num = 22
    
#     # Tạo giá trị event_time hiện tại
#     event_time = int(time.time())
    
    
#     send_request(uid, target_id, num)

