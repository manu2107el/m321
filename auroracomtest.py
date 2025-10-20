import requests
from commodules.aurora import AuroraClient # Assuming the class is in this file

print("--- Example: Using the Hard-coded AuroraClient ---")

# Step 1: Initialize the client. No arguments are needed now.
client = AuroraClient()

# Step 2: Send a message using the pre-configured IP and port
try:
    # Use the client to send the TCP message and get the response
    response_src, response_msg_b64 = client.send_message(src="src", message="test")
    
    # Print the base64-encoded message as requested by the original script
    print(f"Received base64 data: {response_msg_b64}")
    
    # If successful, proceed with the HTTP POST request
    if response_msg_b64:

        payload = {
            "sending_station": "Aurora Station",
            "base64data": response_msg_b64
        }
        
        print(f"Sending payload to HTTP endpoint: {payload}")
        
        # Make the HTTP POST request to the hard-coded URL
        response = requests.post('http://10.1.1.40:2030/put_message', json=payload)
        response.raise_for_status()
        
        print("HTTP POST successful. Server response:")
        print(response.json())
        
except (ConnectionError, ValueError, requests.exceptions.RequestException) as e:
    print(f"An error occurred: {e}")