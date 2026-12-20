import sqlite3
import time
import os
import csv

class Database:

    def __init__(self, db_path="data/sessions.db"):
        os.makedirs("data", exist_ok=True)
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._create_tables()
        print("[INIT] SQLite Data Store Layer Synchronized Successfully.")

    def _create_tables(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp    TEXT,
                participant  TEXT,
                phase        TEXT,
                heart_rate   REAL,
                spo2         REAL,
                sdnn         REAL,
                rmssd        REAL,
                pnn50        REAL,
                lf_power     REAL,
                hf_power     REAL,
                lf_hf        REAL,
                msi          REAL,
                msi_label    TEXT,
                skin_temp    REAL,
                amb_temp     REAL,
                humidity     REAL
            )
        """)
        self.conn.commit()

    def insert(self, data):
        """
        Explicitly maps fields from the acquisition pipeline to avoid 
        dictionary key insertion errors.
        """
        try:
            # Safely parse keys with reliable schema defaults
            timestamp   = data.get('timestamp', time.strftime("%Y-%m-%d %H:%M:%S"))
            participant = data.get('participant', 'Subject_01')
            phase       = data.get('phase', 'Baseline')
            heart_rate  = float(data.get('heart_rate', 0.0))
            spo2        = float(data.get('spo2', 0.0))
            sdnn        = float(data.get('sdnn', 0.0))
            rmssd       = float(data.get('rmssd', 0.0))
            pnn50       = float(data.get('pnn50', 0.0))
            lf_power    = float(data.get('lf_power', 0.0))
            hf_power    = float(data.get('hf_power', 0.0))
            lf_hf       = float(data.get('lf_hf', 1.63))
            msi         = float(data.get('msi', 0.0))
            msi_label   = str(data.get('msi_label', 'Unknown'))
            skin_temp   = float(data.get('skin_temp', -999.0))
            amb_temp    = float(data.get('amb_temp', 0.0))
            humidity    = float(data.get('humidity', 0.0))

            query = """
                INSERT INTO readings (
                    timestamp, participant, phase, heart_rate, spo2, 
                    sdnn, rmssd, pnn50, lf_power, hf_power, 
                    lf_hf, msi, msi_label, skin_temp, amb_temp, humidity
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            
            self.conn.execute(query, (
                timestamp, participant, phase, heart_rate, spo2,
                sdnn, rmssd, pnn50, lf_power, hf_power,
                lf_hf, msi, msi_label, skin_temp, amb_temp, humidity
            ))
            self.conn.commit()
        except Exception as e:
            print(f"[ERROR] Failed to commit packet to SQLite: {e}")

    def get_latest(self, n=100):
        cursor = self.conn.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (n,)
        )
        return cursor.fetchall()

    def export_csv(self, participant, output_path):
        cursor = self.conn.execute(
            "SELECT * FROM readings WHERE participant=? ORDER BY id ASC", (participant,)
        )
        rows = cursor.fetchall()
        cols = [desc[0] for desc in cursor.description]
        
        target_dir = os.path.dirname(output_path)
        if target_dir:
            os.makedirs(target_dir, exist_ok=True)
            
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            writer.writerows(rows)
        print(f"[EXPORT] Session logged successfully to {output_path}")
        return output_path

    def get_phases(self, participant):
        cursor = self.conn.execute(
            "SELECT DISTINCT phase FROM readings WHERE participant=?", (participant,)
        )
        return [row[0] for row in cursor.fetchall()]

    def close(self):
        self.conn.close()