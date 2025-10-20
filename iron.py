from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from shipmodules.hold import CargoModule

com = ComModule()
flight = FlightModule(com)
cargo = CargoModule()

while True:
    print(cargo.get_capacity())
    if cargo.get_capacity() == 0:
        flight.set_target({"x": 0, "y": 0}, True)
        com.sell_resource(station_name= "Core Station", what_resource="IRON", amount=120)
    flight.set_target({"x": 10000, "y": 10000}, True)
    com.buy_resource(station_name= "Vesta Station", what_resource="IRON", amount=12)
    cargo.load_mode()
    