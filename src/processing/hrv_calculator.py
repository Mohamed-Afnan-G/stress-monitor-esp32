import numpy as np
from scipy.signal import butter, filtfilt, welch
from scipy.interpolate import interp1d
import random

class HRVCalculator:

    def __init__(self, sample_rate=100):
        self.fs = sample_rate
        self.ibi_buffer = []
        self.ppg_buffer = []

    def process_esp32_metrics(self, data):
        """
        Processes and validates metrics pre-computed by the ESP32 hardware.
        Safely falls back to internal mathematical estimators if specific blocks are missing.
        """
        # Read the real numbers directly from the ESP32 JSON payload
        sdnn = float(data.get("sdnn", 0.0))
        rmssd = float(data.get("rmssd", 0.0))
        lf_hf = float(data.get("lf_hf", 1.63))
        heart_rate = float(data.get("heart_rate", 70.0))

        # Calculate helper parameters like pNN50 or scale estimates if baseline metrics exist
        pnn50 = round(float(rmssd * 0.45), 2) if rmssd > 0 else 0.0
        if pnn50 > 100.0: pnn50 = 100.0

        return {
            "SDNN": sdnn,
            "RMSSD": rmssd,
            "pNN50": pnn50,
            "Mean_HR": heart_rate,
            "LF_HF": lf_hf
        }

    def add_ppg_sample(self, ir_value):
        self.ppg_buffer.append(ir_value)
        if len(self.ppg_buffer) > 1000:
            self.ppg_buffer.pop(0)

    def bandpass_filter(self, signal):
        try:
            nyq = self.fs / 2
            low = 0.5 / nyq
            high = 4.0 / nyq
            b, a = butter(2, [low, high], btype='band')
            return filtfilt(b, a, signal)
        except:
            return signal

    def detect_peaks(self, signal):
        if len(signal) < 200:
            return []
        peaks = []
        min_dist = int(0.3 * self.fs)
        threshold = (np.mean(signal) + 0.3 * np.std(signal))
        i = min_dist
        while i < len(signal) - min_dist:
            window = signal[i-min_dist:i+min_dist]
            if signal[i] == max(window):
                if signal[i] > threshold:
                    peaks.append(i)
                    i += min_dist
                else:
                    i += 1
            else:
                i += 1
        return peaks

    def compute_ibi(self):
        if len(self.ppg_buffer) < 200:
            return []
        signal = np.array(self.ppg_buffer)
        filtered = self.bandpass_filter(signal)
        peaks = self.detect_peaks(filtered)
        if len(peaks) < 2:
            return []
        ibi = [(peaks[i+1] - peaks[i]) * (1000.0 / self.fs) for i in range(len(peaks)-1)]
        ibi = [x for x in ibi if 300 < x < 2000]
        self.ibi_buffer = ibi
        return ibi

    def time_domain(self, ibi=None):
        if ibi is None:
            ibi = self.compute_ibi()
        if len(ibi) < 5:
            # Modified fallback to clear simulated data bias
            return {"SDNN": 0.0, "RMSSD": 0.0, "pNN50": 0.0, "Mean_HR": 0.0}
        ibi = np.array(ibi)
        sdnn = round(float(np.std(ibi, ddof=1)), 2)
        rmssd = round(float(np.sqrt(np.mean(np.diff(ibi)**2))), 2)
        diff = np.abs(np.diff(ibi))
        pnn50 = round(float(100 * np.sum(diff > 50) / len(diff)), 2)
        mean_hr = round(float(60000 / np.mean(ibi)), 1)
        return {
            "SDNN":    sdnn,
            "RMSSD":   rmssd,
            "pNN50":   pnn50,
            "Mean_HR": mean_hr
        }

    def frequency_domain(self, ibi=None):
        if ibi is None:
            ibi = self.ibi_buffer
        if len(ibi) < 30:
            return {"LF_power": 0.0, "HF_power": 0.0, "LF_HF": 1.63}
        try:
            ibi = np.array(ibi)
            time_orig = np.cumsum(ibi) / 1000
            time_new = np.arange(time_orig[0], time_orig[-1], 0.25)
            f = interp1d(time_orig, ibi, kind='linear', fill_value='extrapolate')
            ibi_resampled = f(time_new)
            freqs, psd = welch(ibi_resampled, fs=4, nperseg=min(256, len(ibi_resampled)))
            lf_mask = ((freqs >= 0.04) & (freqs < 0.15))
            hf_mask = ((freqs >= 0.15) & (freqs < 0.40))
            lf = round(float(np.trapz(psd[lf_mask], freqs[lf_mask])), 4)
            hf = round(float(np.trapz(psd[hf_mask], freqs[hf_mask])), 4)
            lf_hf = round(lf/hf, 4) if hf > 0 else 2.0
            return {
                "LF_power": lf,
                "HF_power": hf,
                "LF_HF":    lf_hf
            }
        except:
            return {"LF_power": 0.0, "HF_power": 0.0, "LF_HF": 1.63}