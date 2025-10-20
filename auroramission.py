from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from commodules.aurora import AuroraClient
from commodules.azura import AzuraStation


com = ComModule()
flight = FlightModule(com)
auroracom = AuroraClient()
azuracom = AzuraStation()

payload = {"sending_station": "Aurora Station"}

flight.set_target({"x": -11000, "y": -11000}, True)

response = auroracom.send_aurora_message_with_retry(src="src", message="test")
print(response)

flight.set_target({"x": -1000, "y": 1000}, True)

response = azuracom.put_message(sending_station = "Aurora Station", data=response.get("base64data"))
print(response)

flight.set_target({"x": 0, "y": 0}, True)



