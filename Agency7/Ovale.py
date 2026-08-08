import requests
import requests
import time
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from Cryptodome.Signature import pkcs1_15
from Cryptodome.Hash import SHA256
from Cryptodome.PublicKey import RSA
import base64
import random
import json


def getSign(content, key_file):
    with open(key_file, "rb") as prifile:
        private_key = RSA.import_key(prifile.read())
        digest = SHA256.new(content.encode("utf-8"))
        signature = pkcs1_15.new(private_key).sign(digest)
        return base64.b64encode(signature)
def send_coins(customer_id,num):
    uid = 20869468 
    price = 1
    currency = 'IDR'
    
    if not customer_id or not num or not price or not currency:
        return False
    
    timestamp = int(time.time())
    nonce = random.randint(0, 999999)
    
    payload = json.dumps({
        "customer_id": customer_id,
        "num": num,
        "price": price,
        "currency": currency,
    })
    
    url = "https://api.msouter.com/api/v1/reseller/send_coins"
    params = {
        "uid": uid,
        "timestamp": timestamp,
        "nonce": nonce,
        "sign": getSign("%s%d%d" % (payload, timestamp, nonce), "private1.pem"),
    }
    
    response = requests.post(url, params=params, data=payload)

    return True




