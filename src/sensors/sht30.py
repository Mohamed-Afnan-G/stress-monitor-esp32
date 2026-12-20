try:
    import smbus2
except ImportError:
    smbus2 = None
import time
import random

class SHT30:
    I2C_ADDRESS = 0x44

    def __init__(self, bus=1, simulate=False):
        self.simulate = simulate
        if not simulate:
            try:
                self.bus = smbus2.SMBus(bus)
                print("SHT30 initialized OK")
            except Exception as e:
                print(f"SHT30 not found: {e}")
                print("Switching to simulation mode")
                self.simulate = True

    def read(self):
        if self.simulate:
            # Simulated ambient temperature
            # and humidity for lab environment
            temperature = round(
                random.uniform(21.0, 23.0), 2)
            humidity = round(
                random.uniform(45.0, 60.0), 2)
            return temperature, humidity

        try:
            self.bus.write_i2c_block_data(
                self.I2C_ADDRESS, 0x24, [0x00])
            time.sleep(0.02)

            raw = self.bus.read_i2c_block_data(
                self.I2C_ADDRESS, 0x00, 6)

            raw_temp = (raw[0] << 8) | raw[1]
            temperature = -45 + (175 * raw_temp / 65535)

            raw_hum = (raw[3] << 8) | raw[4]
            humidity = 100 * raw_hum / 65535

            return round(temperature, 2), round(humidity, 2)

        except Exception as e:
            print(f"SHT30 read error: {e}")
            return None, None

    def close(self):
        if not self.simulate:
            self.bus.close()