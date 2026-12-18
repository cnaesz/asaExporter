import requests
import json

URL = "https://asa.tci.ir/tec/AjaxServices/Entity/Refresh.ashx"

session = requests.Session()

payload = {
    "DATA": json.dumps(
        {
            "Name": "Wendia.Common.ServiceDesk.Case, Wendia.Common (ID=,PK=143568302)",
            "Culture": "fa-IR",
            "Pk": "143568302",
            "searchView": "",
            "AttachmentFolder": "143568302",
            "Properties": {},
            "Frags": {}
        },
        ensure_ascii=False
    ),
    "pk": "143568302"
}

response = session.post(
    URL,
    data=payload,
    headers={
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
    }
)

print(response.status_code)
print(response.text)