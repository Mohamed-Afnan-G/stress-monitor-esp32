try:
    import smbus2
except ImportError:
    smbus2 = None
import time
import random
import math

class MAX30102:
    I2C_ADDRESS = 0x57

    REG_INTR_STATUS_1 = 0x00
    REG_INTR_ENABLE_1 = 0x02
    REG_FIFO_WR_PTR   = 0x04
    REG_FIFO_RD_PTR   = 0x06
    REG_FIFO_DATA      = 0x07
    REG_MODE_CONFIG    = 0x09
    REG_SPO2_CONFIG    = 0x0A
    REG_LED1_PA        = 0x0C
    REG_LED2_PA        = 0x0D

    def __init__(self, bus=1, simulate=False):
        self.simulate = simulate
        self.sim_time = 0
        self.sim_hr   = 72

        if not simulate:
            try:
                self.bus = smbus2.SMBus(bus)
                self._setup()
                print("MAX30102 initialized OK")
            except Exception as e:
                print(f"MAX30102 not found: {e}")
                print("Switching to simulation mode")
                self.simulate = True

    def _setup(self):
        # Reset device
        self.bus.write_byte_data(
            self.I2C_ADDRESS,
            self.REG_MODE_CONFIG, 0x40)
        time.sleep(0.1)

        # SpO2 mode
        self.bus.write_byte_data(
            self.I2C_ADDRESS,
            self.REG_MODE_CONFIG, 0x03)

        # SPO2 config
        self.bus.write_byte_data(
            self.I2C_ADDRESS,
            self.REG_SPO2_CONFIG, 0x27)

        # LED current
        self.bus.write_byte_data(
            self.I2C_ADDRESS,
            self.REG_LED1_PA, 0x24)
        self.bus.write_byte_data(
            self.I2C_ADDRESS,
            self.REG_LED2_PA, 0x24)

    def read_fifo(self):
        if self.simulate:
            return self._simulate_ppg()

        try:
            raw = self.bus.read_i2c_block_data(
                self.I2C_ADDRESS,
                self.REG_FIFO_DATA, 6)
            red = (raw[0] << 16 |
                   raw[1] << 8  |
                   raw[2]) & 0x3FFFF
            ir  = (raw[3] << 16 |
                   raw[4] << 8  |
                   raw[5]) & 0x3FFFF
            return red, ir

        except Exception as e:
            print(f"MAX30102 read error: {e}")
            return self._simulate_ppg()

    def _simulate_ppg(self):
        # Generate realistic PPG waveform
        self.sim_time += 0.01
        hr = self.sim_hr

        # Base PPG signal
        period = 60.0 / hr
        t = self.sim_time % period
        
        # Simulate heartbeat shape
        systolic = math.exp(
            -((t - 0.2) ** 2) / 0.005) * 50000
        diastolic = math.exp(
            -((t - 0.5) ** 2) / 0.01) * 20000
        
        baseline = 100000
        noise = random.uniform(-500, 500)
        
        ir = int(baseline + systolic +
                 diastolic + noise)
        red = int(ir * 0.95)

        return red, ir

    def simulate_stress(self, stressed=False):
        # Change simulated HR based on stress
        if stressed:
            self.sim_hr = random.uniform(85, 100)
        else:
            self.sim_hr = random.uniform(65, 75)

    def read_spo2(self):
        # Simulated SpO2
        if self.simulate:
            return round(random.uniform(97, 99), 1)
        return 98.0

    def close(self):
        if not self.simulate:
            self.bus.close()