from shipmodules.com import ComModule
from shipmodules.flight import FlightModule
from shipmodules.laser import LaserModule
import time

com = ComModule()
flight = FlightModule(com)
laser = LaserModule(com)


flight.set_target({"x": 13382, "y": 11300}, True)
laser.set_angle_to_coords({"x": 13582, "y": 11300})
while True:
    laser.activate()
    time.sleep(7)
