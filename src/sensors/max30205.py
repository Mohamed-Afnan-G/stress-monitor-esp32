try:
    import smbus2
except ImportError:
    smbus2 = None
import time
import random

class MAX30205:
    I2C_ADDRESS = 0x48
    REG_TEMP    = 0x00
    REG_CONFIG  = 0x01

    def __init__(self, bus=1, simulate=False):
        self.simulate = simulate
        if not simulate:
            try:
                self.bus = smbus2.SMBus(bus)
                self.bus.write_byte_data(
                    self.I2C_ADDRESS,
                    self.REG_CONFIG, 0x00)
                print("MAX30205 initialized OK")
            except Exception as e:
                print(f"MAX30205 not found: {e}")
                print("Switching to simulation mode")
                self.simulate = True

    def read_temperature(self):
        if self.simulate:
            # Simulated skin temperature
            # Normal: 36.0 - 37.0
            # Stress: drops to 34.0 - 35.5
            base = 36.5
            variation = random.uniform(-0.5, 0.5)
            return round(base + variation, 3)
        
        try:
            raw = self.bus.read_i2c_block_data(
                self.I2C_ADDRESS,
                self.REG_TEMP, 2)
            value = (raw[0] << 8) | raw[1]
            if value > 32767:
                value -= 65536
            temperature = value * 0.00390625
            return round(temperature, 3)
        except Exception as e:
            print(f"Temperature read error: {e}")
            return None

    def close(self):
        if not self.simulate:
            self.bus.close()