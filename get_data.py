import xmlrpc.client
import time
import base64

URL = "http://10.1.1.40:2024/RPC2"

def fetch_and_process_data():
    try:
        server = xmlrpc.client.ServerProxy(URL)
        
        result = server.receive()
        
        if result:
            for destination, binary_data in result:
                raw_bytes = binary_data.data
                base64_encoded_bytes = base64.b64encode(raw_bytes)
                base64_string = base64_encoded_bytes.decode('utf-8')
            
                print(f"Destination: {destination}")
                print(f"Base64 Encoded Data: {base64_string}\n")
    
    except Exception as e:
        print(f"An error occurred: {e}")

while True:
    fetch_and_process_data()
    time.sleep(5)