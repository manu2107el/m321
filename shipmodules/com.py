import requests
import json

class ComModule:
    
    BASE_URL = "http://10.1.1.40:2011"

    def __init__(self):
        
        self.session = requests.Session()

    def _make_request(self, method, endpoint, data=None):
        
        url = f"{self.BASE_URL}{endpoint}"
        try:
            if method == 'POST':
                response = self.session.post(url, json=data)
            elif method == 'GET':
                response = self.session.get(url)
            else:
                return {"kind": "error", "message": f"Unsupported HTTP method: {method}"}

            response.raise_for_status()  # Raises an exception for bad status codes (e.g., 404, 500)
            return response.json()
        except requests.exceptions.HTTPError as http_err:
            print(f"HTTP error occurred: {http_err}")
            return {"kind": "error", "message": f"HTTP error: {http_err}"}
        except requests.exceptions.RequestException as req_err:
            print(f"Request error occurred: {req_err}")
            return {"kind": "error", "message": f"Request error: {req_err}"}
        except json.JSONDecodeError:
            print("Failed to decode JSON from response.")
            return {"kind": "error", "message": "Invalid JSON response."}

    def get_position(self):
        return self._make_request('GET', '/pos')

    def get_stations_in_reach(self):
        
        print("Getting stations in reach...")
        return self._make_request('GET', '/stations_in_reach')

    def buy_resource(self, station_name, what_resource, amount):
        
        print(f"Buying {amount} of {what_resource} from {station_name}...")
        payload = {"station": station_name, "what": what_resource, "amount": amount}
        return self._make_request('POST', '/buy', data=payload)

    def sell_resource(self, station_name, what_resource, amount):
        
        print(f"Selling {amount} of {what_resource} to {station_name}...")
        payload = {"station": station_name, "what": what_resource, "amount": amount}
        return self._make_request('POST', '/sell', data=payload)

    def buy_item(self, station_name, what_item):
        print(f"Buying item '{what_item}' from {station_name}...")
        payload = {"station": station_name, "what": what_item}
        return self._make_request('POST', '/buy_item', data=payload)

if __name__ == "__main__":
    com = ComModule()

    position_data = com.get_position()
    print("Position Data:", position_data)

    stations_data = com.get_stations_in_reach()
    print("\nStations in Reach:", stations_data)

    buy_response = com.buy_resource(station_name="Core Station", what_resource="GOLD", amount=2)
    print("\nBuy Resource Response:", buy_response)

    sell_response = com.sell_resource(station_name="Core Station", what_resource="IRON", amount=2)
    print("\nSell Resource Response:", sell_response)

    buy_item_response = com.buy_item(station_name="Core Station", what_item="nice item")
    print("\nBuy Item Response:", buy_item_response)