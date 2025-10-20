import socket
import struct
import base64
import time

class AuroraClient:
    
    # Pre-configured server details as class attributes
    SERVER_IP = "10.1.1.40"
    SERVER_PORT = 2031

    def __init__(self):
        pass

    def _encode_message(self, src: str, message: str) -> bytes:

        src_bytes = src.encode('utf-8')
        msg_bytes = message.encode('utf-8')

        total_length = 1 + len(src_bytes) + len(msg_bytes)

        payload = struct.pack('>H', total_length)
        payload += struct.pack('B', len(src_bytes))
        payload += src_bytes
        payload += msg_bytes
        
        return payload

    def _decode_response(self, response_data: bytes) -> tuple[str, bytes]:
        if len(response_data) < 3:
            raise ValueError("Incomplete response received")
            
        total_len = struct.unpack('>H', response_data[0:2])[0]
        src_len = response_data[2]
        
        if len(response_data) < 3 + src_len:
            raise ValueError("Incomplete response received, source length mismatch")

        src = response_data[3:3+src_len].decode('utf-8')
        msg = base64.b64encode(bytes(response_data[3+src_len:])).decode('utf-8')
        
        return src, msg
        
    def send_message(self, src: str, message: str) -> tuple[str, str]:
        encoded_message = self._encode_message(src, message)

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((self.SERVER_IP, self.SERVER_PORT))
                s.sendall(encoded_message)
                data = s.recv(4096)

                decoded_src, msg = self._decode_response(data)
                
                return {"dest": decoded_src, "base64data": msg}
                
        except socket.error as e:
            raise ConnectionError(f"Socket error: {e}") from e
        except ValueError as e:
            raise ValueError(f"Decoding error: {e}") from e
    
    
    def send_aurora_message_with_retry(self, src, message):
        for _ in range(5):
            try:
                response = self.send_message(src=src, message=message)
                if response and response.get("base64data"): return response
            except:
                pass  # Ignore exceptions and retry
            time.sleep(0.5)
        return None