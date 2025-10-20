from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from shipmodules.laser import LaserModule
import time

com = ComModule()
flight = FlightModule(com)
laser = LaserModule(com)


flight.set_target({"x": -60000, "y": 9000}, True)