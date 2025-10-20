import requests
import json
import time
from tqdm import tqdm

class CargoModule:
    """
    Manages communication with a cargo hold API, with an automatically adjusting
    API request delay. The delay shortens on success and lengthens on errors.
    """
    BASE_URL = "http://10.1.1.40:2012"
    
    # Constants for delay adjustment
    SUCCESS_THRESHOLD = 5
    DELAY_DECREMENT = 0.05  # seconds
    DELAY_INCREMENT = 0.1   # seconds
    MAX_DELAY = 2.0         # seconds
    
    def __init__(self, api_delay_ms=300):
        self.session = requests.Session()
        self.api_delay_s = api_delay_ms / 1000.0
        self.consecutive_successes = 0
        print(f"Initial API request delay set to {self.api_delay_s} seconds.")

    def _make_request(self, method, endpoint, data=None, max_retries=5):
        """
        Handles API requests, including retries, exponential backoff, and
        automatic delay adjustment based on success/failure.
        """
        url = f"{self.BASE_URL}{endpoint}"
        retries = 0
        while retries < max_retries:
            try:
                if method == 'POST':
                    response = self.session.post(url, json=data, timeout=10)
                elif method == 'GET':
                    response = self.session.get(url, timeout=10)
                else:
                    return {"kind": "error", "message": f"Unsupported HTTP method: {method}"}

                response.raise_for_status()

                # On success, decrement delay if conditions are met
                self.consecutive_successes += 1
                if self.consecutive_successes >= self.SUCCESS_THRESHOLD:
                    self.api_delay_s = max(0.0, self.api_delay_s - self.DELAY_DECREMENT)
                    self.consecutive_successes = 0 # Reset counter

                return response.json()
            
            except requests.exceptions.HTTPError as http_err:
                # Reset success counter on any error
                self.consecutive_successes = 0
                if http_err.response.status_code == 500:
                    # On 500 error, increment delay and apply exponential backoff
                    self.api_delay_s = min(self.MAX_DELAY, self.api_delay_s + self.DELAY_INCREMENT)
                    time.sleep(0.001 ** retries)
                    retries += 1
                else:
                    print(f"HTTP error occurred: {http_err}")
                    return {"kind": "error", "message": f"HTTP error: {http_err}"}
            
            except requests.exceptions.RequestException as req_err:
                self.consecutive_successes = 0
                print(f"Request error occurred: {req_err}")
                return {"kind": "error", "message": f"Request error: {req_err}"}
            
            except json.JSONDecodeError:
                self.consecutive_successes = 0
                print("Failed to decode JSON from response.")
                return {"kind": "error", "message": "Invalid JSON response."}
        
        return {"kind": "error", "message": f"Failed after {max_retries} retries."}

    def get_hold(self):
        print("Getting cargo hold summary...")
        return self._make_request('GET', '/hold')

    def get_structure(self):
        return self._make_request('GET', '/structure')

    def swap_adjacent(self, coords_a, coords_b):
        payload = {"a": coords_a, "b": coords_b}
        result = self._make_request('POST', '/swap_adjacent', data=payload)
        time.sleep(self.api_delay_s)
        return result

    def is_top_row_full(self):
        print("Checking if the top row is full...")
        hold_structure_response = self.get_structure()
        if hold_structure_response.get("kind") != "success" or "hold" not in hold_structure_response:
            print("Error getting hold structure to check top row.")
            return False
        
        hold = hold_structure_response["hold"]
        if not hold:
            return False
        
        top_row = hold[0]
        return all(item is not None for item in top_row)

    def load_mode(self):
        print("Starting 'sand fall' load mode...")
        
        # Get the initial hold structure to calculate the total number of moves.
        hold_structure_response = self.get_structure()
        if hold_structure_response.get("kind") != "success" or not hold_structure_response["hold"]:
            print("Error getting hold structure for load mode. Stopping.")
            return

        hold_structure = hold_structure_response["hold"]
        rows, cols = len(hold_structure), len(hold_structure[0])
        
        # Calculate the total number of moves required by counting empty spaces below items.
        total_moves = 0
        for y in range(rows - 2, -1, -1):
            for x in range(cols):
                # Count the number of moves needed for this column
                # An item needs to fall one spot for each empty space below it
                if hold_structure[y][x] is not None:
                    empty_spaces_below = 0
                    for k in range(y + 1, rows):
                        if hold_structure[k][x] is None:
                            empty_spaces_below += 1
                    total_moves += empty_spaces_below

        if total_moves == 0:
            print("Load mode complete. No moves are required.")
            return
            
        from tqdm import tqdm
        with tqdm(total=total_moves, desc="Total Sand Fall Progress") as pbar:
            while True:
                swapped_in_pass = False
                hold_structure_response = self.get_structure()
                if hold_structure_response.get("kind") != "success" or not hold_structure_response["hold"]:
                    print("Error getting hold structure for load mode. Stopping.")
                    return
                hold_structure = hold_structure_response["hold"]

                for y in range(rows - 2, -1, -1):
                    for x in range(cols):
                        if hold_structure[y][x] is not None and hold_structure[y + 1][x] is None:
                            coords_a = {"x": x, "y": y}
                            coords_b = {"x": x, "y": y + 1}
                            
                            swap_result = self.swap_adjacent(coords_a, coords_b)
                            pbar.update(1)
                            
                            if swap_result.get("kind") != "success":
                                print(f"Swap failed at ({x},{y}). Aborting load mode.")
                                return
                            
                            swapped_in_pass = True
                            
                            hold_structure[y + 1][x], hold_structure[y][x] = hold_structure[y][x], hold_structure[y + 1][x]

                if not swapped_in_pass:
                    break
        print("\nOptimized 'sand fall' load mode complete.")
    
    def get_capacity(self):
        hold_status = self.get_hold()
        if hold_status.get("kind") == "success":
            return hold_status["hold"]["hold_free"]

# --- Example Usage ---
if __name__ == "__main__":
    
    cargo_api = CargoModule(api_delay_ms=350)

    hold_summary = cargo_api.get_hold()
    print("\nInitial Cargo Hold Summary:")
    print(json.dumps(hold_summary, indent=2))

    hold_summary_after_unload = cargo_api.get_hold()
    print("\nCargo Hold Summary after Unload Mode:")
    print(json.dumps(hold_summary_after_unload, indent=2))

    hold_structure_after_unload = cargo_api.get_structure() # Corrected call here
    print("\nCargo Hold Structure after Unload Mode:")
    print(json.dumps(hold_structure_after_unload, indent=2))

    is_full = cargo_api.is_top_row_full()
    print(f"\nIs the top row full? {is_full}")
    
    print("\n--- Running LOAD MODE ---")
    cargo_api.load_mode()

    hold_summary_after_load = cargo_api.get_hold()
    print("\nCargo Hold Summary after Load Mode:")
    print(json.dumps(hold_summary_after_load, indent=2))

    hold_structure_after_load = cargo_api.get_structure() # Corrected call here
    print("\nCargo Hold Structure after Load Mode:")
    print(json.dumps(hold_structure_after_load, indent=2))
