import requests
import json
import math
from shipmodules.com import ComModule

class LaserModule:
    
    BASE_URL = "http://10.1.1.40:2018"

    def __init__(self, com_module: ComModule):
        self.session = requests.Session()
        self.com_module = com_module

    def _make_request(self, method, endpoint, data=None):
        url = f"{self.BASE_URL}{endpoint}"
        try:
            if method == 'POST':
                response = self.session.post(url)
            elif method == 'PUT':
                response = self.session.put(url, json=data)
            elif method == 'GET':
                response = self.session.get(url)
            else:
                return {"kind": "error", "message": f"Unsupported HTTP method: {method}"}

            response.raise_for_status()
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

    def activate(self):
        print("Activating laser module...")
        return self._make_request('POST', '/activate')

    def deactivate(self):
        print("Deactivating laser module...")
        return self._make_request('POST', '/deactivate')

    def set_angle(self, angle):
        print(f"Setting laser angle to {angle} degrees...")
        payload = {"angle": angle}
        return self._make_request('PUT', '/angle', data=payload)

    def get_state(self):
        print("Getting laser module state...")
        return self._make_request('GET', '/state')

    def set_angle_to_coords(self, target_coords):
        print(f"Aiming laser at coordinates: {target_coords}...")
        
        pos_response = self.com_module.get_position()
        
        if pos_response.get("kind") != "success":
            print("Failed to get ship's position. Cannot aim laser.")
            return pos_response
        
        current_pos = pos_response["pos"]
        ship_x = current_pos["x"]
        ship_y = current_pos["y"]
        ship_angle_deg = current_pos.get("angle", 0)

        target_x = target_coords.get("x")
        target_y = target_coords.get("y")

        if target_x is None or target_y is None:
            return {"kind": "error", "message": "Invalid target coordinates provided."}

        print(f"Ship's current position: x={ship_x}, y={ship_y}, angle={ship_angle_deg}")

        ship_angle_cartesian_deg = (90 - ship_angle_deg + 360) % 360
        print(f"Converted ship angle (Cartesian): {ship_angle_cartesian_deg:.2f} degrees")

        dx = target_x - ship_x
        dy = target_y - ship_y

        absolute_angle_rad = math.atan2(dy, dx)
        absolute_angle_deg = math.degrees(absolute_angle_rad)
        print(f"Absolute angle to target: {absolute_angle_deg:.2f} degrees")
        
        relative_angle_deg = absolute_angle_deg - ship_angle_cartesian_deg

        relative_angle_deg = -relative_angle_deg
        
        normalized_angle_deg = (relative_angle_deg + 360) % 360
        print(f"Calculated relative angle for laser: {normalized_angle_deg:.2f} degrees")
        
        return self.set_angle(normalized_angle_deg)
