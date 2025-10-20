import asyncio
import websockets
import json
import base64

async def elyse_receive_and_encode():
    uri = "ws://10.1.1.40:2026/api"
    base64_string = None 

    try:
        async with websockets.connect(uri) as websocket:
            message = await websocket.recv()
            data = json.loads(message)
            print(f"response: {data}")

            if 'msg' in data:
                if isinstance(data['msg'], list):
                    msg_bytes = bytes(data['msg'])
                    base64_bytes = base64.b64encode(msg_bytes)
                    base64_string = base64_bytes.decode('utf-8')
                    print("Converted list of integers to Base64 string.")
                
                else:
                    print("Unsupported 'msg' data type.")

            await websocket.close()
            
    except Exception as e:
        print(f"An error occurred: {e}")

    return base64_string

base64_output = asyncio.run(elyse_receive_and_encode())
if base64_output:
    print(f"\nFinal Base64 String to send to another API: {base64_output}")