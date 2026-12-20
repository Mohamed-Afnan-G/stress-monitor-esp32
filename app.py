from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from acquisition import DataAcquisitionPipeline
import os

app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)

pipeline = DataAcquisitionPipeline()

# Track state modifications
current_participant = "P001"
current_phase = "Baseline"
latest_vitals = {}

@app.route('/')
def index():
    """Renders the HTML Dashboard UI interface."""
    return render_template('index.html')

@app.route('/api/sensor_input', methods=['POST'])
def receive_sensor_input():
    global latest_vitals
    raw_json = request.get_json(silent=True)
    if not raw_json:
        return jsonify({"status": "rejected", "reason": "Missing payload"}), 400

    # Inject our active dashboard configurations into data object
    raw_json['participant'] = current_participant
    raw_json['phase'] = current_phase

    processed_data = pipeline.process_sensor_input(raw_json)
    if processed_data:
        latest_vitals = processed_data
        return jsonify({"status": "success"}), 200
    return jsonify({"status": "error"}), 500

@app.route('/api/dashboard', methods=['GET'])
def fetch_dashboard_data():
    if not latest_vitals:
        return jsonify({"status": "pending"}), 200
    return jsonify(latest_vitals), 200

@app.route('/api/participant', methods=['POST'])
def update_participant():
    global current_participant
    data = request.get_json(silent=True) or {}
    current_participant = data.get('participant', 'P001')
    print(f"[SESSION] Target Participant set to: {current_participant}")
    return jsonify({"status": "updated"}), 200

@app.route('/api/phase', methods=['POST'])
def update_phase():
    global current_phase
    data = request.get_json(silent=True) or {}
    current_phase = data.get('phase', 'Baseline')
    print(f"[SESSION] Experiment Phase altered to: {current_phase}")
    return jsonify({"status": "updated"}), 200

@app.route('/api/export', methods=['GET'])
def export_session_csv():
    target_pid = request.args.get('participant', current_participant)
    filename = f"data/export_{target_pid}.csv"
    try:
        pipeline.db.export_csv(target_pid, filename)
        if os.path.exists(filename):
            return send_file(filename, as_attachment=True)
        return jsonify({"status": "error", "reason": "File creation issue"}), 500
    except Exception as e:
        return jsonify({"status": "error", "reason": str(e)}), 500

if __name__ == '__main__':
    print("\n[START] Launching Stress Monitor Server on port 5000...")
    # This MUST say 0.0.0.0 so it accepts incoming Wi-Fi connections!
    app.run(host='0.0.0.0', port=5000, debug=True)