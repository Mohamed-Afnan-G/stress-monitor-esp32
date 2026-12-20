\# Stress Monitor: Impact of Stress on Basic Physiological Signals



Final Year Project, Department of Electrical \& Electronics Engineering,

Sri Lanka Institute of Information Technology (SLIIT), 2026.



Supervisor: Dr. Lakmini Malasinghe



A low-cost, real-time stress monitoring system that reads physiological

signals from three I2C sensors, computes heart rate variability (HRV)

features and a Mental Stress Index (MSI), and shows everything on a live

web dashboard.



\## Features



\- Sensor drivers for MAX30102 (PPG, heart rate, SpO2), MAX30205 (skin

&#x20; temperature) and SHT30 (ambient temperature and humidity)

\- HRV processing: SDNN, RMSSD, pNN50, LF power, HF power, LF/HF ratio

\- Mental Stress Index based on Wu et al. (2019); MSI > 0.22 = high stress

\- Flask + Flask-SocketIO dashboard with 6 live charts and 8 metric cards

\- Experiment phase buttons (Baseline, Stroop, Cold Pressor, Mental

&#x20; Arithmetic, Recovery) that timestamp each phase

\- SQLite logging and one-click CSV export

\- ESP32 firmware that sends sensor data to the dashboard over WiFi

## Dashboard Screenshots

![Baseline phase](images/dashboard_baseline.png)
![Stress phase](images/dashboard_stress.png)

\## System Overview



```

MAX30102 / MAX30205 / SHT30  --I2C-->  ESP32  --WiFi (HTTP POST)-->  Flask server

&#x20;                                                                       |

&#x20;                                                             WebSocket (1 Hz)

&#x20;                                                                       |

&#x20;                                                             Browser dashboard

```



\## Project Structure



```

stress\_monitor/

├── esp32/                  Arduino firmware for the ESP32

├── src/

│   ├── sensors/            Sensor drivers (Python)

│   ├── processing/         HRV and MSI calculation

│   └── storage/            SQLite database and CSV export

├── templates/              Dashboard HTML

├── static/                 Dashboard CSS and JavaScript

├── acquisition.py          Shared data and acquisition logic

└── app.py                  Flask web server

```



\## Hardware



| Component | Purpose | I2C address |

|---|---|---|

| ESP32 dev board | Processing and WiFi | n/a |

| MAX30102 | PPG, heart rate, SpO2 | 0x57 |

| MAX30205 | Skin temperature | 0x48 |

| SHT30 | Ambient temperature and humidity | 0x44 |



ESP32 I2C pins: SDA = GPIO 21, SCL = GPIO 22. 4.7 kOhm pull-up resistors

are used on SDA and SCL.



\## Setup



\### Dashboard (laptop)



```

pip install flask flask-socketio numpy scipy pandas

python app.py

```



Open http://localhost:5000 in a browser.



\### ESP32



1\. Open `esp32/stress\_monitor\_esp32.ino` in Arduino IDE.

2\. Install the SparkFun MAX3010x, Adafruit SHT31 and ArduinoJson libraries.

3\. Set your WiFi name, WiFi password and laptop IP address at the top of the file.

4\. Upload to the ESP32, then open Serial Monitor at 115200 baud.



The ESP32 sends JSON to `http://<laptop-ip>:5000/api/sensor\_input`.



\## Important Notes and Limitations



\- This project did not complete a participant study. Our Raspberry Pi Zero

&#x20; W failed late in the project, and we moved to an ESP32.

\- Values shown in the report as expected stress responses are

&#x20; literature-based reference values (Wu et al. 2019, Kim et al. 2018),

&#x20; not measurements from participants.

\- The dashboard was demonstrated with simulated data and with live ESP32

&#x20; sensor readings. The sensors were not validated against a clinical

&#x20; reference device.

\- This is a research prototype, not a medical device.



\## Future Work



\- Validate MAX30102 readings against a reference pulse oximeter

\- Collect real participant data using the stress protocols

\- Personalised machine learning classifiers

\- Add electrodermal activity sensing and a mobile app



\## References



1\. W. Wu et al., "Quantitative assessment for self-tracking of acute stress

&#x20;  based on triangulation principle in a wearable sensor system," IEEE

&#x20;  JBHI, vol. 23, no. 2, 2019.

2\. H. G. Kim et al., "Stress and heart rate variability: A meta-analysis

&#x20;  and review of the literature," Psychiatry Investigation, 2018.

3\. Task Force of the ESC and NASPE, "Heart rate variability: Standards of

&#x20;  measurement, physiological interpretation and clinical use,"

&#x20;  Circulation, 1996.



\## Author



Mahroof Mohamed Afnan (EN21394942), software and dashboard.

Hardware by Ilmul Hakeem Ashary Zehsany.

