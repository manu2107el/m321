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
        mining_coords = {"x": -95175, "y": -90773}
        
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
                    print(f"\nBeginning to mine...")
                    
                    try:
                        while True:
                            # Check cargo status periodically
                            hold_status = cargo.get_hold()
                            if hold_status.get("kind") == "success":
                                if hold_status["hold"]["hold_free"] == 0:
                                    print("Cargo hold is full. Breaking mining loop.")
                                    break # Exit mining loop to sell cargo

                        
                                # Angle the laser
                                angle_response = laser.set_angle_to_coords({"x": -95375, "y": -90773})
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