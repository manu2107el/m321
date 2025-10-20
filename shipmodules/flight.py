import requests
import json
import time
import math
from tqdm import tqdm

from shipmodules.com import ComModule

class FlightModule:
    
    BASE_URL = "http://10.1.1.40:2009"

    def __init__(self, com_module: ComModule):
        self.session = requests.Session()
        self.com_module = com_module

    def _make_request(self, method, endpoint, data=None):
        url = f"{self.BASE_URL}{endpoint}"
        try:
            if method == 'POST':
                response = self.session.post(url, json=data)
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

    def _wait_for_arrival(self, target_x, target_y, tolerance=20):
        """
        Waits for the robot to arrive at a target position.
        
        Displays a progress bar in the console using the tqdm library.
        """
        print("Waiting for arrival...")

        # Get the initial position to calculate the total distance.
        initial_pos_response = self.com_module.get_position()
        if initial_pos_response.get("kind") != "success":
            print("Failed to get initial position. Exiting.")
            return

        initial_pos = initial_pos_response["pos"]
        initial_distance = math.sqrt((target_x - initial_pos["x"])**2 + (target_y - initial_pos["y"])**2)
        
        # Handle the case where the object is already at the target
        if initial_distance <= tolerance:
            print("Arrival confirmed! Object is already at the target.")
            return

        # Initialize the progress bar with the initial distance as the total
        with tqdm(total=initial_distance, unit="units", desc="Progress", bar_format="{l_bar}{bar}| {n:.2f}/{total:.2f} [{elapsed}<{remaining}, {rate_fmt}{postfix}]") as pbar:
            while True:
                pos_response = self.com_module.get_position()
                
                if pos_response.get("kind") == "success":
                    current_pos = pos_response["pos"]
                    current_x = current_pos["x"]
                    current_y = current_pos["y"]
                    
                    distance = math.sqrt((target_x - current_x)**2 + (target_y - current_y)**2)
                    
                    # Calculate the number of units moved since the last update
                    units_moved = initial_distance - distance - pbar.n
                    pbar.update(units_moved)
                    
                    # Update the postfix with the remaining distance
                    pbar.set_postfix_str(f"({distance:.2f} units remaining)")

                    if distance <= tolerance:
                        pbar.update(pbar.total - pbar.n)  # Ensure the bar is full
                        pbar.close()
                        print("\nArrival confirmed!")
                        break
                else:
                    print("\nFailed to get position, retrying...")
                    
                time.sleep(0.01)

    def set_target(self, target, wait_for_completion=False):
        print(f"Setting target to: {target}...")
        # Mock setting the target in the comms module
        payload = {"target": target}
        response = self._make_request('POST', '/set_target', data=payload) 

        if wait_for_completion and isinstance(target, dict) and "x" in target and "y" in target:
            self._wait_for_arrival(target["x"], target["y"])
        
        return response

    def idle(self):
        print("Setting module to idle mode...")
        payload = {"target": "idle"}
        return self._make_request('POST', '/set_target', data=payload)

    def stop(self):
        print("Stopping module movement...")
        payload = {"target": "stop"}
        return self._make_request('POST', '/set_target', data=payload)
    
if __name__ == "__main__":
    com = ComModule()
    flight = FlightModule(com_module=com)

    response_idle = flight.idle()
    print("Response for 'idle':", response_idle)
    
    response_coords = flight.set_target({"x": 25000, "y": 10000}, wait_for_completion=True)
    print("\nResponse for coordinates:", response_coords)
    
    response_stop = flight.stop()
    print("\nResponse for 'stop':", response_stop)
    
    response_station = flight.set_target("Core Station")
    print("\nResponse for 'Core Station':", response_station)
