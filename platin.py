import time
import json
import sys
import os
import math

from shipmodules.laser import LaserModule
from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from shipmodules.scanner import ScannerModule
from shipmodules.hold import CargoModule

def find_nearest_target(current_position, detected_objects):
    """
    Finds the nearest object with the type "Platin Mountain" from a list of detected objects.

    Args:
        current_position (dict): A dictionary with 'x' and 'y' coordinates of the ship.
        detected_objects (list): A list of dictionaries, where each dictionary represents
                                 a detected object with its position and type.

    Returns:
        dict or None: A dictionary of the nearest target object's position and type,
                      or None if no "Platin Mountain" is found.
    """
    min_distance = float('inf')
    nearest_target = None
    if not detected_objects:
        return None

    for obj in detected_objects:
        if obj.get('name') == 'Platin Mountain':
            target_pos = obj.get('pos', {})
            distance = math.sqrt(
                (target_pos.get('x', 0) - current_position.get('x', 0))**2 +
                (target_pos.get('y', 0) - current_position.get('y', 0))**2
            )
            if distance < min_distance:
                min_distance = distance
                nearest_target = target_pos
    return nearest_target


def main():
    """
    Main function to execute the mission sequence.
    """
    try:
        # Initialize the modules
        com = ComModule()
        laser = LaserModule(com)
        flight = FlightModule(com)
        scanner = ScannerModule()
        cargo = CargoModule()
        
        # Define the mission parameters
        mining_coords = {"x": 49789, "y": 76828}
        resource_to_mine = "Platin Mountain"
        
        while True:
            # Check if inventory is full before starting a new mining cycle
            hold_status = cargo.get_hold()
            if hold_status.get("kind") == "success":
                if hold_status["hold"]["hold_free"] == 0:
                    print("Inventory is already full. Skipping mining and flying to sell...")
                else:
                    # Step 1: Fly to the mining coordinates
                    print(f"Executing mission: Flying to mining coordinates {mining_coords}...")
                    response_fly_mine = flight.set_target(mining_coords, wait_for_completion=True)
                    if response_fly_mine.get("kind") != "success":
                        print(f"Failed to fly to mining location. Response: {response_fly_mine}")
                        time.sleep(10)
                        continue

                    # Step 1.5: Run load mode to move existing cargo down
                    print("\nArrived at coordinates. Running load mode to prepare for mining...")
                    cargo.load_mode()
                    
                    # Step 2: Mine the resource continuously until the cargo hold is full
                    print(f"\nBeginning to mine {resource_to_mine}...")
                    
                    try:
                        failed_scans = 0
                        while True:
                            # Check cargo status periodically
                            hold_status = cargo.get_hold()
                            if hold_status.get("kind") == "success":
                                if hold_status["hold"]["hold_free"] == 0:
                                    print("Cargo hold is full. Breaking mining loop.")
                                    break # Exit mining loop to sell cargo

                            # Get the latest detected objects on demand
                            detected_objects = scanner.get_latest_objects()
                            
                            if not detected_objects:
                                # If no objects are detected (queue empty), wait a bit and try again.
                                print("No detected objects received. Waiting for a new scan.")
                                time.sleep(2)
                                continue

                            print("Found detected objects.")
                            # Corrected method: get position from the com module
                            current_position = com.get_position()
                            nearest_platin_mountain = find_nearest_target(current_position, detected_objects)
                            
                            if nearest_platin_mountain:
                                failed_scans = 0 # Reset the counter on success
                                print(f"Nearest {resource_to_mine} found at {nearest_platin_mountain}.")

                                # Angle the laser
                                angle_response = laser.set_angle_to_coords(nearest_platin_mountain)
                                if angle_response.get("kind") != "success":
                                    print(f"Failed to set laser angle. Response: {angle_response}. Waiting...")
                                    time.sleep(10)
                                    continue

                                # Wait for the laser to be ready
                                while True:
                                    state = laser.get_state()
                                    if state.get("is_active") or state.get("is_cooling_down"):
                                        print("Laser is active or cooling down. Waiting...")
                                        time.sleep(1)
                                    else:
                                        break

                                # Activate the laser
                                print("Activating laser...")
                                activate_response = laser.activate()
                                if activate_response.get("kind") != "success":
                                    print(f"Failed to activate laser. Response: {activate_response}. Waiting...")
                                    time.sleep(10)
                                    continue

                                # New logic to check if the top row is full and run load mode
                                if cargo.is_top_row_full():
                                    print("Top row is full, running load mode...")
                                    cargo.load_mode()
                            else:
                                failed_scans += 1
                                print(f"Platin Mountain not detected. Failed scans: {failed_scans}. Detected objects: {detected_objects}")
                                if failed_scans > 10: # Increased threshold to prevent premature restart
                                    print("Exceeded maximum failed scans. Assuming target is gone and restarting mission.")
                                    break # Breaks the `while` loop, leading to the `finally` block and then the outer loop.

                    except Exception as e:
                        print(f"An error occurred while consuming messages: {e}. Attempting to reconnect...")
                        time.sleep(5) # Wait before attempting to reconnect
                        continue # Restart the mining loop
                    finally:
                        scanner.close()
            
            # Step 3: Return to core station and sell
            print("\nCargo hold is full. Flying to coordinates {'x': 0, 'y': 0} (Core Station)...")
            response_fly_core = flight.set_target({"x": 0, "y": 0}, wait_for_completion=True)
            if response_fly_core.get("kind") != "success":
                print(f"Failed to fly to Core Station. Response: {response_fly_core}")
                time.sleep(10)
                continue

            # Step 3.5: Run unload mode to prepare cargo for selling
            print("\nArrived at Core Station. Running unload mode to prepare for selling...")
            
            print("\nSelling all resources...")
            hold_status = cargo.get_hold()
            if hold_status.get("kind") == "success":
                stations = com.get_stations_in_reach()
                if stations.get("kind") == "success" and stations["stations"].get("Core Station"):
                    sellable_resources = stations["stations"]["Core Station"]["resources"]
                    for resource, quantity in hold_status["hold"]["resources"].items():
                        if resource in sellable_resources:
                            print(f"Selling {quantity} of {resource}...")
                            sell_response = com.sell_resource("Core Station", resource, quantity)
                            if sell_response.get("kind") != "success":
                                print(f"Failed to sell {resource}. Response: {sell_response}. Waiting...")
                                time.sleep(10)
                                continue
                        else:
                            print(f"Resource {resource} is not sellable at Core Station.")
                else:
                    print("Failed to get sellable resources from Core Station.")
            
            print("\nMission complete. Returning to mining location to repeat.")

    except Exception as e:
        print(f"An error occurred during the mission: {e}")
        scanner.close()
        time.sleep(5)

if __name__ == "__main__":
    main()