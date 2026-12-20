import time
import math

class DataAcquisitionPipeline:
    def __init__(self):
        print("[INIT] Data Acquisition Pipeline Ready.")

    def process_sensor_input(self, data):
        """
        Receives raw JSON data packet from the ESP32, normalizes fields,
        and runs backend verification checks.
        """
        if not data:
            return None

        # Extract data with safe fallbacks
        processed_metrics = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "heart_rate": int(data.get("heart_rate", 0)),
            "spo2": float(data.get("spo2", 0.0)),
            "sdnn": float(data.get("sdnn", 0.0)),
            "rmssd": float(data.get("rmssd", 0.0)),
            "lf_hf": float(data.get("lf_hf", 0.0)),
            "msi": float(data.get("msi", 0.0)),
            "msi_label": str(data.get("msi_label", "Unknown")),
            "skin_temp": float(data.get("skin_temp", -999.0)),
            "amb_temp": float(data.get("amb_temp", 0.0)),
            "humidity": float(data.get("humidity", 0.0))
        }

        # Handle fallback alerts for disconnected hardware
        if processed_metrics["skin_temp"] == -999.0:
            print("[WARN] MAX30205 Body Temp sensor reporting error (-999.0 C). Check wiring.")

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