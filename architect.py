from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from shipmodules.laser import LaserModule
from shipmodules.hold import CargoModule
import time

com = ComModule()
flight = FlightModule(com)
laser = LaserModule(com)
cargo = CargoModule()


flight.set_target({"x": -108503, "y": -108888}, True)

while True:
    cargo.load_mode()
