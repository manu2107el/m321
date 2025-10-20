import shipmodules.laser as LaserModule
import shipmodules.com as ComModule

com = ComModule()

laser = LaserModule(com)

while True:
    print(laser.getState())