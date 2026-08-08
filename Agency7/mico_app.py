import requests
import json
def recharge_account(userId, amount):
    url = 'https://agent.micoworld.net/login.do'
    session = requests.Session()
    # Define the form data
    url = "https://agent.micoworld.net/login.do"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
        "Referer": "https://agent.micoworld.net/login",
        "Origin": "https://agent.micoworld.net",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    cookies = {
        "XSRF-TOKEN": "f828b72b-ed0c-4256-adcf-13974a0afd36",
    }
    session.cookies.update(cookies)
    data = {
        "_csrf": "f828b72b-ed0c-4256-adcf-13974a0afd36",
        "g-recaptcha-response": "03AFcWeA7cmNc_VnuS0Qo_GQdVdVF-9SW_nkGD-Z_s4ZcevOOOLiasllj04QQUnTSQ3N1qKDXQG6dSpcMKoYl5NEDZ6OGBYiaoG8UjPCMDDZWfqDvLv4OK0fCy0xh2TlrxAXFnl2mjzFpjSi2nI1inZyDwJ48JOwZIKosqQxJgUTAmFSbJLEQrcmf31dk2xSfmsJHUJnps4yOjevE-81CJb6BcSeUrQaIvBtLbymMsZYc-xYpADW9GJF0EA-Yld2KbMnx-hHpMECZZDCxH8GBApKnpDUq1sqW4GHRjdOuj463_9h6BADkTgpNGheGHaBe_ZAkIzG6zWPlrFR4bpmH2CXxXTn_oY_TDr7witjmFp6Kca6E9_RFfb04AKlB6fnCUBqyIumXGlxXl-zpnOvs_d3q9EAiUTQHNtKccFWMo_6Pu7zmhiIr7r0GGVls0612l-EkRfMhIeid2KyEeruRqzaxELDztIFP8Fl7jL8nxQQgTP7psb5BOl5-SRQH615Se7UgU3sLzot5PjqiSsRNLu4ZeL_1d7cbGKN7sB0tdDps5EkkIbFBb0igVodFrZKthFN6v9zP9hVKjgFtUf0WwxYfsmhE6vg16nJtjh3tUJgUe4yDMT1grnq-N41S_ZbQeEI3OQt38W_VgW76FOGl6mfsmpocy7CUE0O7d-Q3DQoBZqsF9ccY6YgqN_Kloy5Xs4I17NNfq2t_8Q8lkRYhHQf6gv75UztAuuRU3X2pYG0vvrj7RuxavVoRZqH1_ipyh0NlOhcD0t2z7HWaxSOk5IQtNt9zAWF_LNklOqPV5FgUzAz73J_qE5IREebRyUvnqsZYc8c8pFrK2WNQ2kuGNTpzo2kBOFSm0V0bM8b9QQULAlFkwiUoaZtI784kMNOGaZGAnW4vFFZ0pk7C_bUn24PXZy4y15NFXEhkVmRXejGfZW07wlRyQPaz6uak6L10UMnyGSK225Y5I4qa0HAE-SRNNG3I0JWkdaFtkBhkLA4oERPjODJ7fFHzLjJjI9bnwIwA_A0DlpQYbyzVZYkWHooBqc_vvrsfe4yVMS0sVS-Q85EMqVBPwIvqNlMRaOAFEIfa7JPlMz29PFg4a5mAv9ut0AuyUXmN9hh9vF9Imux-lOFNsBFJBaxpQLalBDSTQ-Y6fXUc1GK_7vtMrwK1GCrdgrzjnvdEIHf8iJqoj_uwKSK3ugEMg6K6aznMuD50tboyyySie7iIULTnY988oB2aiiDSBUhL3_fZxlMi_ItTXnoBdC-y6xpsinRzNMuUjQQP1h81H_bDE_sIRKxr_B_dCEAczoe-uysVDTdrWqQAw88VJPeuUSAyfKd-wTTTAgEOZMh5lwzKQIKZ2huRDx6hD6QIMboYRmSnmiazeAY-7edDVXZ-9f7LhBbeoYAMeDPLMBA6a_DbipdJBozsY8_kX9Y0Yj4djolmNKXQIb917mBvawIXse0C2BU6EeedRNx2vaNoV0fS9WY2m4zxIopZeZW8579WhFthks7ou0T7K4jMv0R0MZa99HSVLwD2Hvc8JnjI8ymvN0YIIj5jZARidJz39z8Bs7GgLpw2XQg038FNybQI_J2OfhYMxZVRAFx4jaZxzzcND3nJgFOFRUpr3-vVeokGMm3UvOVCi9tz328KBqQhWFb7FatESPG6xmog5kqoVz_wr1ab8zZPbqi-FQuiavDy2mSs-MrmXQ-2d9PlFGh-p5DrPJW9r56lcwkhl16FmFUc-L1XR9qP0qPHL4e0EnI5CZQnvV-BL0edHqvaPP8P1sHX2sqs2XTCfyVnJN05Wmdh9reyJIlP2ZEyyRHYNlymSOMs-FI37CXx32HgTaL4O69wcz9T0mOo5tfVflF4d6OO2oNtajf_71_VvIhjG9PWpz2vufkQW-8UdKupXF0DHaYYLXBpedBZqhuynufjqQ_DF3TTs8-nKynoB-vT06dxQLVCzAT469J8RpU-ZKLm9_Y0sQM6lFKgx7ZEisFlHjx-4",
        "device-token-v2": "v2:0YYBl5owS8YEl42n9AfgLgPgTqrKo2U8uRZkXmBo2Rzgf/eA+VMfDtthZwYEzpVw5Tk9QRQxxwQ9xXpM7WXuP+t4NxfvL0IfzQTk6Xj6GBTkJxodwml6z7FtRNl4fJI4mRXRlSseLftAwNAS4i8jI9xzeWgOFuS8C4gYNHjk4QyDtUF4vFJA1lGQDDw9rljhdLFwkKVAWSaZpxd8CJDzhE8PVpR6dig75m+BloH5nnr/GW0ouWeHse54Xr28C9tFiQOo", 
        "email": "Mico.dailyxu@gmail.com",
        "password": "NguyenHuy29@"
    }
    
    # Make the POST request with cookies included
    response = session.post(url,headers=headers, data=data, cookies=cookies, allow_redirects=True)



    url = 'https://agent.micoworld.net/agency/recharge'
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json, text/plain, */*',

        'X-XSRF-TOKEN': 'f828b72b-ed0c-4256-adcf-13974a0afd36',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36'
    }
    data = {
        "amount": amount,
        "currency": "VND",
        "currencyAmount": 1,
        "desc": ["", "", ""],
        "device-token-v2": "v2:0YYBy0dtnMVZARsgkuIOG1dwc8/4km06XoFJ63ZSYmtQmKbKETD4uL9x7o0e/g504VG+m2GEYhQP8lzBF8hFwlI0XeU4DF6T8X5ELYLiTFiOUOzl5SCU1Qhehf3q0a4wOMhBheInCpKw7pJHl2KeCpGiPqGPWIDP/BLarxgb8wW8Lb7RkB7MXcW/2MZuhCIiUyh09tRNU7eDIE4+VJmiMs4ZVujrXPW/ZAAamYfK0M/5aEiOWF68Ai/QiSr7GqvFaI+ESfWh2g==",
        "g-recaptcha-response": "03AFcWeA6Jc2visauf_EKmec_TZ-K-PLNkzE-QCmKDNdrxPxT2RuL0NYQOEUR8EjfNmZCK2y_XKemK0ZHizHcEV5UY_w07zc01VtEmq-TEXI20RcW4LOk1vCCAkd3lHD7U1Ce1w69J2RtdkorEVu8nle6YAC1_mpdbsYrVp_RCQvhpWZ8_-eMIkSUPELKzuihO0uQYc5iOz3U87JFMSKcSmRaBNfRrSseYr6pYeV_iTcX3mb1w1tftOR4RoDnLY51bPVqtO0oFZFP5f5o0kNFXDoT0-1SdG5-RVNc2OCwBS1NU7GyIxdtqWkObEpKevr73HIX4aSX241OA8obMscDuXXzv4GNmIXOPp6frM3_MQl_6kLg06AMVCx7v3xUsZoRwOEbXREhoKDlXK10I1leDEMFwwAsyI_qotfyopD_0ISy3z7Ec4xtSIgyCQCiCXFadeCsgMdONWs3oiPIilh_tYRdJaSWvW_UXANRC8HIrhBl0g1DKADLK3ohQW1fk7T00HWxtKs0uaIuKK_xGJ2Gl04xPiLeg-eUsEUVfc0_uoLKZnofWDaHnIffW4Hngkci-kJeniphZfaHgg7QfBGOARpn3UkiqsGxWs42QWCsr21Cbg0x43iu8Mc9ZLr5VNz-N5fEozX63efMvPtSes_Y39kZvqboBGoc3cnZXTZFRJoyIQvq1CamAjUJF_Y4ZleqHRtFeyA2c8MJQpvucZtNOUGsEfqcp37rtGsIOKO78muW1zjJa4it6NspDI-0liy3A9cBsi_ApNYoCp20bPELENLj_QmkWimMtm1nftjGXqO87vb3VyZF33vR4wusW7UNoVG3VTa4jydbuIXKVxHdxoSm3JnYzK29BiVpwMQLrFkKgpRC4GZtvCX-9mrjZa-bQ56fxCUUdfWjt5hl_KMWlvH6RN7gC7WZfHB4oqw_qGK26_7od22ktFGOlI-RA8J5VpWUfVLpyXLjtY4BRTcS7WkxYDWJUgpeSJuGBqWn8A64iFFYGxcPX8ElILtYiDx2N81MDBvgLwGYucYUp_LBWwqsutNge5a1WPv9bu_cwe0KJTiM006UG7IC0lQeqLIUNLLRTQSAoyY6Ni00_biPG8q3WnDIcdWx_aoQ4MxTaFsDF9x0pd0Geu483Av0FDewiDHol_u1MSLP99g83dOP7K-O3ebEzcA90WlUnldzmBK10_lWjS-jF3LmL8UspyjqALBYphuIFILgYxMtNannlrH7TpV7WYQJREo2jVacpvny7vljrDXzhsPXShq-bdFTFHPJyg-H6RWHXiBQAQZCN083tEyBSjLLUiCvAx0IhQiWO4r5hjF0nKSBp1f0DCJ2jaET98dcGEfCWxQ5sWal5fOp1_c_aGc4eu4mQwbaHmT9j6nkTnCRDLW193Q3cOw6lyFXhiRGyWlS9I0rT-1g2oXV9S2zf_40AKoJYWOEL5Zo_KjfUGH2A5QonLHrpUyQxwgD9z3FDi32ICO19N8hddhn2od_SZwBmqtN82XIhnuD4SffpmX7JrUa6ivl-OdjGVrr44pGNzq97A5SSLG9oIuoskobmLQSqdYSVwgf7Xsi4jq_iv6Gz-gBDTBu8TMwt71m4O2nrYjKmCsQzq9QYqdybnEt87v8m-03Va_G-gwRCOtSEUWTKRyU-1mQl0GqG-9upLjlipgdruzg27eUCZLvRr47quFoUEdRBB61v-Rq8WjR05aQfKjlXTEV3kvUkVKIJ5a9GHTpXrrkZ-9RpXLY64ar7IINCmFceG2x9pTD71HcLTOSMcahVfDeiGRHx3v7WqGT_yo0g5UB4Qb7OD17-I2EkANigm9V2ZsAeYXkaKK6eMOj9WEr1IlD9OJNW9eqwsCPWFvNhdNYQ44MZpUVTbNmOh6pqg4LYGjdyoHm2qfDI7CVyWA0OPdTc5iEypLJujJmMI3mYCqw9R8UCc_vtai7_fcHlDfY5pL6xq6Apg3LptJAHDfZRTEtagxnNwDH1C6luSFB8c2RZqrDOrgPSJY9FVECttA",
        "userId": userId
    }

    response = session.post(url, headers=headers, json=data)

    return response.status_code, response.json()['data']['errorMsg']

# Example usage
# status_code, response_json = recharge_account(userId=100405226, amount=1)
# print(status_code)
# print(response_json)
