import time
import os
import sys

# Ensure Python can see the submodules inside the src directory
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from processing.hrv_calculator import HRVCalculator
from processing.msi_calculator import MSICalculator

class DataAcquisitionPipeline:
    def __init__(self):
        # Initialize our validated computational classes
        self.hrv_calc = HRVCalculator()
        self.msi_calc = MSICalculator()
        print("[INIT] Data Acquisition Pipeline Integrated with HRV & MSI Engines.")

    def process_sensor_input(self, data):
        """
        Receives raw JSON data packet from the ESP32, passes it through the 
        calculation engines, and returns structural metrics.
        """
        if not data:
            return None

        # 1. Pull the metrics out of the incoming ESP32 transmission payload
        raw_hr = int(data.get("heart_rate", 0))
        raw_spo2 = float(data.get("spo2", 0.0))
        raw_sdnn = float(data.get("sdnn", 0.0))
        raw_rmssd = float(data.get("rmssd", 0.0))
        raw_lf_hf = float(data.get("lf_hf", 1.63))
        skin_temp = float(data.get("skin_temp", -999.0))
        amb_temp = float(data.get("amb_temp", 0.0))
        humidity = float(data.get("humidity", 0.0))

        # 2. Route through our validated Python processors to guarantee integrity
        hrv_metrics = self.hrv_calc.process_esp32_metrics(data)
        computed_msi = self.msi_calc.compute(raw_sdnn, raw_lf_hf, raw_hr)
        msi_label = self.msi_calc.classify(computed_msi)

        # 3. Consolidate everything into a unified production object
        processed_metrics = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "heart_rate": raw_hr,
            "spo2": raw_spo2,
            "sdnn": hrv_metrics["SDNN"],
            "rmssd": hrv_metrics["RMSSD"],
            "pnn50": hrv_metrics["pNN50"],
            "lf_hf": hrv_metrics["LF_HF"],
            "msi": computed_msi if computed_msi is not None else 0.0,
            "msi_label": msi_label,
            "skin_temp": skin_temp,
            "amb_temp": amb_temp,
            "humidity": humidity
        }

        # Catch hardware level connection drops early
        if processed_metrics["skin_temp"] == -999.0:
            print("[WARN] MAX30205 Body Temp sensor reporting error (-999.0 C). Check I2C jumper wires.")

        self.log_to_console(processed_metrics)
        return processed_metrics

    def log_to_console(self, metrics):
        """Prints a clean data assessment layout directly to the host console."""
        print("\n" + "="*40)
        print(f" TIME      : {metrics['timestamp']}")
        print(f" VITALS    : {metrics['heart_rate']} BPM | SpO2: {metrics['spo2']}%")
        print(f" HRV STATS : SDNN: {metrics['sdnn']}ms | RMSSD: {metrics['rmssd']}ms | LF/HF: {metrics['lf_hf']}")
        print(f" STRESS METRIC (MSI): {metrics['msi']} -> [{metrics['msi_label']}]")
        
        temp_str = "ERROR" if metrics['skin_temp'] == -999.0 else f"{metrics['skin_temp']} C"
        print(f" BODY TEMP : {temp_str}")
        print(f" ROOM CLIMATE: {metrics['amb_temp']} C | Humidity: {metrics['humidity']}%")
        print("="*40)