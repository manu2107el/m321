import pika
import json
import time

class ScannerModule:
    EXCHANGE = 'scanner/detected_objects'
    EXCHANGE_TYPE = 'fanout'
    HOST = "10.1.1.40"
    PORT = 2014

    def __init__(self):
        self.connection = None
        self.channel = None
        self.queue_name = ''
        self._connect()

    def _connect(self):
        try:
            print(f"Connecting to AMQP broker at {self.HOST}:{self.PORT}...")
            self.connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=self.HOST, port=self.PORT)
            )
            self.channel = self.connection.channel()
            self.channel.exchange_declare(exchange=self.EXCHANGE, exchange_type=self.EXCHANGE_TYPE)
            result = self.channel.queue_declare(queue='', exclusive=True)
            self.queue_name = result.method.queue
            self.channel.queue_bind(exchange=self.EXCHANGE, queue=self.queue_name)
            print("Connection successful. Ready to get detected objects.")
        except pika.exceptions.AMQPConnectionError as e:
            print(f"Failed to connect to AMQP broker: {e}")
            self.connection = None
            self.channel = None

    def get_latest_objects(self):
        if not self.channel:
            print("No active connection to the AMQP broker.")
            return None

        latest_objects = None
        while True:
            method_frame, properties, body = self.channel.basic_get(self.queue_name, auto_ack=True)
            if method_frame:
                try:
                    latest_objects = json.loads(body.decode('utf-8'))
                except json.JSONDecodeError:
                    print("Failed to decode JSON from message body.")
                    continue
            else:
                break
        
        return latest_objects

    def close(self):
        """Closes the connection to the AMQP broker."""
        if self.connection and self.connection.is_open:
            print("Closing AMQP connection...")
            self.connection.close()