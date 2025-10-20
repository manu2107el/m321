import pika
import json
import requests
import sys
import time

SCANNER_HOST = "10.1.1.40"
SCANNER_PORT = 2014
SCANNER_EXCHANGE = 'scanner/detected_objects'

STEERING_URL = "http://10.1.1.40:2009/set_target"

def send_target_command(target_data):
    payload = {"target": target_data}
    
    if isinstance(target_data, str):
        print(f"Setting target by name: {target_data}")
    elif isinstance(target_data, dict):
        x, y = target_data.get('x'), target_data.get('y')
        print(f"Setting target by coordinates: x={x}, y={y}")
        payload = {"target": target_data}

    try:
        data = json.dumps(payload)
        headers = {'Content-Type': 'application/json'}
        response = requests.post(STEERING_URL, data=data, headers=headers)
        response.raise_for_status() # Raise an HTTPError for bad responses (4xx or 5xx)
        print("Command sent successfully.")
    except requests.exceptions.RequestException as e:
        print(f"Error sending command: {e}")
    except json.JSONDecodeError:
        print(f"Failed to parse JSON response from steering module.")

def main():
    connection = None
    tracked_object_name = None

    try:
        print("Connecting to RabbitMQ...")
        connection = pika.BlockingConnection(pika.ConnectionParameters(host=SCANNER_HOST, port=SCANNER_PORT))
        channel = connection.channel()

        channel.exchange_declare(exchange=SCANNER_EXCHANGE, exchange_type='fanout')

        result = channel.queue_declare(queue='', exclusive=True)
        queue_name = result.method.queue

        channel.queue_bind(exchange=SCANNER_EXCHANGE, queue=queue_name)
        
        print("Listening for a scan result to display available objects...")
        initial_scan_body = None
        for method_frame, properties, body in channel.consume(queue=queue_name, auto_ack=True):
            initial_scan_body = body
            channel.stop_consuming()
            break
        
        if not initial_scan_body:
            print("No initial scan data received. Exiting.")
            return

        try:
            detected_objects = json.loads(initial_scan_body.decode('utf-8'))
            if not detected_objects:
                print("No objects detected in the initial scan. Exiting.")
                return

            print("\n--- Detected Objects ---")
            for i, obj in enumerate(detected_objects):
                name = obj.get('name', 'N/A')
                pos = obj.get('pos', {})
                x = pos.get('x', 'N/A')
                y = pos.get('y', 'N/A')
                print(f"{i}: {name} (pos: x={x}, y={y})")
            print("------------------------\n")

            selection_valid = False
            while not selection_valid:
                user_input = input("Enter the number of the object to track (or 'q' to quit): ")
                if user_input.lower() == 'q':
                    print("Quitting...")
                    return
                
                try:
                    selection = int(user_input)
                    if 0 <= selection < len(detected_objects):
                        selected_object = detected_objects[selection]
                        tracked_object_name = selected_object.get('name')
                        if tracked_object_name:
                            send_target_command(tracked_object_name)
                            selection_valid = True
                        else:
                            print("Selected object has no name. Please try again.")
                    else:
                        print("Invalid number. Please enter a number from the list.")
                except ValueError:
                    print("Invalid input. Please enter a number.")
            
        except json.JSONDecodeError:
            print("Failed to decode JSON from initial scan message body. Exiting.")
            return

        print(f"\nNow continuously tracking '{tracked_object_name}'...")
        print("Press Ctrl+C to stop the script.")

        def callback(ch, method, properties, body):
            nonlocal tracked_object_name
            try:
                current_objects = json.loads(body.decode('utf-8'))
                
                found_target = next((obj for obj in current_objects if obj.get('name') == tracked_object_name), None)
                
                if found_target and found_target.get('pos'):
                    send_target_command(found_target.get('pos'))
                else:
                    print(f"Warning: Tracked object '{tracked_object_name}' not found in the latest scan.")
            except json.JSONDecodeError:
                print("Failed to decode JSON from message body.")
            except Exception as e:
                print(f"An error occurred in the callback: {e}")

        channel.basic_consume(queue=queue_name, on_message_callback=callback, auto_ack=True)
        channel.start_consuming()

    except pika.exceptions.AMQPConnectionError as e:
        print(f"Could not connect to RabbitMQ server: {e}")
        print("Please ensure the host and port are correct and the server is running.")
    except KeyboardInterrupt:
        print("\nScript terminated by user.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
    finally:
        if connection and connection.is_open:
            print("Closing connection.")
            connection.close()

if __name__ == "__main__":
    main()
