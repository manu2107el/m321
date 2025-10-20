import time
from shipmodules.hold import CargoModule

def main():
    """
    A simple demo script to test the unload and load modes of the cargo hold.
    """
    try:
        cargo = CargoModule()

        print("--- Initializing Cargo Mode Demo ---")

        # Get and print the initial hold structure
        print("\nGetting initial hold structure...")
        initial_structure = cargo.get_structure()
        if initial_structure.get("kind") == "success":
            print("Initial Hold Structure:")
            print(initial_structure["hold"])
        else:
            print("Failed to get hold structure:", initial_structure)
            return

        # Run unload mode
        print("\nRunning unload mode...")
        cargo.unload_mode()
        
        # Get and print the structure after unloading
        print("\nGetting hold structure after unload mode...")
        unloaded_structure = cargo.get_structure()
        if unloaded_structure.get("kind") == "success":
            print("Hold Structure after Unload Mode:")
            print(unloaded_structure["hold"])
        else:
            print("Failed to get hold structure after unload:", unloaded_structure)
            return

        # Run load mode
        print("\nRunning load mode...")
        cargo.load_mode()

        # Get and print the structure after loading
        print("\nGetting hold structure after load mode...")
        loaded_structure = cargo.get_structure()
        if loaded_structure.get("kind") == "success":
            print("Hold Structure after Load Mode:")
            print(loaded_structure["hold"])
        else:
            print("Failed to get hold structure after load:", loaded_structure)
            return

        print("\n--- Demo Complete ---")

    except Exception as e:
        print(f"An error occurred during the demo: {e}")

if __name__ == "__main__":
    main()
