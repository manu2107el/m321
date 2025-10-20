import base64
import requests

class AzuraStation:

    def __init__(self, ip_address="10.1.1.40", port=2030):

        self._base_url = f"http://{ip_address}:{port}"

    def put_message(self, sending_station: str, data: str) -> dict:

        endpoint = f"{self._base_url}/put_message"
        payload = {
            "sending_station": sending_station,
            "base64data": data
        }
        try:
            response = requests.post(endpoint, json=payload)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error sending message: {e}")
            return {"kind": "error", "message": str(e)}

    def get_messages(self) -> dict:
        endpoint = f"{self._base_url}/messages_for_other_stations"
        try:
            response = requests.get(endpoint)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"Error retrieving messages: {e}")
            return {"kind": "error", "message": str(e)}