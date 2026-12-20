// ── CHART SETUP ──────────────────────────

function makeChart(id, label, color, maxPoints=50) {
  const ctx = document.getElementById(id);
  if (!ctx) return null;
  return new Chart(ctx.getContext('2d'), {
    type: 'line',
    data: {
      labels: [],
      datasets: [{
        label: label,
        data: [],
        borderColor: color,
        backgroundColor: color + '22',
        borderWidth: 2,
        pointRadius: 0,
        fill: true,
        tension: 0.4
      }]
    },
    options: {
      animation: false,
      responsive: true,
      maintainAspectRatio: true,
      scales: {
        x: { display: false },
        y: {
          beginAtZero: false,
          grid: { color: '#21262d' },
          ticks: {
            color: '#8b949e',
            font: { size: 10 }
          }
        }
      },
      plugins: {
        legend: { display: false }
      }
    }
  });
}

// Create all charts
const charts = {
  hr:   makeChart('chart-hr',   'HR',   '#2ecc71'),
  sdnn: makeChart('chart-sdnn', 'SDNN', '#2e75b6'),
  lfhf: makeChart('chart-lfhf', 'LF/HF','#9b59b6'),
  msi:  makeChart('chart-msi',  'MSI',  '#f39c12'),
  temp: makeChart('chart-temp', 'Temp', '#1abc9c')
};

function addPoint(chart, value, maxPoints=50) {
  if (!chart || value === null || value === undefined) return;
  const now = new Date().toLocaleTimeString();
  chart.data.labels.push(now);
  chart.data.datasets[0].data.push(parseFloat(value));
  if (chart.data.labels.length > maxPoints) {
    chart.data.labels.shift();
    chart.data.datasets[0].data.shift();
  }
  chart.update('none');
}

// ── HTTP DATA POLLING ENGINE ────────────────

function pollSensorData() {
  fetch('/api/dashboard')
    .then(response => response.json())
    .then(d => {
      // If the backend cache is populated, update the interface
      if (d.status !== 'pending') {
        document.getElementById('status').innerHTML = '🟢 Connected';
        updateCards(d);
        updateCharts(d);
      } else {
        document.getElementById('status').innerHTML = '🟡 Awaiting Sync';
      }
    })
    .catch(err => {
      document.getElementById('status').innerHTML = '🔴 Disconnected';
      console.error("Dashboard engine polling error:", err);
    });
}

// Start polling immediately every 1000ms (1 second)
setInterval(pollSensorData, 1000);

// ── UPDATE CARDS ──────────────────────────

function updateCards(d) {
  // Heart Rate
  setVal('val-hr', d.heart_rate, 0);
  colorCard('card-hr', d.heart_rate, 90, 110);

  // SpO2
  setVal('val-spo2', d.spo2, 1);
  colorCard('card-spo2', d.spo2, 95, 98, true);

  // HRV
  setVal('val-sdnn',  d.sdnn,  2);
  setVal('val-rmssd', d.rmssd, 2);
  setVal('val-lfhf',  d.lf_hf, 3);

  // MSI
  setVal('val-msi', d.msi, 4);
  const msiLabel = document.getElementById('val-msi-label');
  if (msiLabel && d.msi_label) {
    msiLabel.textContent = d.msi_label;
  }

  // Color MSI card
  const msiCard = document.getElementById('card-msi');
  if (msiCard && d.msi !== null) {
    msiCard.className = 'card ' + (d.msi > 0.22 ? 'stress-high' : 'stress-normal');
  }

  // Temperature
  if (d.skin_temp === -999.0) {
    const el = document.getElementById('val-temp');
    if (el) el.textContent = 'ERROR';
  } else {
    setVal('val-temp', d.skin_temp, 1);
  }

  // Ambient
  setVal('val-amb', d.amb_temp, 1);
  const humEl = document.getElementById('val-humidity');
  if (humEl && d.humidity !== null) {
    humEl.textContent = d.humidity.toFixed(1) + '% RH';
  }
}

function setVal(id, value, decimals=1) {
  const el = document.getElementById(id);
  if (!el) return;
  el.textContent = (value !== null && value !== undefined)
    ? parseFloat(value).toFixed(decimals)
    : '--';
}

function colorCard(id, value, warn, danger, inverse=false) {
  const card = document.getElementById(id);
  if (!card || value === null) return;
  card.className = 'card';
  if (!inverse) {
    if (value > danger) card.classList.add('stress-high');
    else if (value > warn) card.classList.add('stress-medium');
    else card.classList.add('stress-normal');
  } else {
    if (value < warn) card.classList.add('stress-high');
    else card.classList.add('stress-normal');
  }
}

// ── UPDATE CHARTS ─────────────────────────

function updateCharts(d) {
  addPoint(charts.hr,   d.heart_rate);
  addPoint(charts.sdnn, d.sdnn);
  addPoint(charts.lfhf, d.lf_hf);
  addPoint(charts.msi,  d.msi);
  if (d.skin_temp !== -999.0) {
    addPoint(charts.temp, d.skin_temp);
  }
}

// ── SESSION CONTROLS ──────────────────────

function setPhase(phase) {
  fetch('/api/phase', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ phase: phase })
  })
  .then(() => {
    document.getElementById('phase-display').textContent = 'Phase: ' + phase;
    document.querySelectorAll('.phase-btn').forEach(btn => {
      btn.classList.toggle('active', btn.textContent.trim() === phase);
    });
    addLog('Phase → ' + phase, 'phase');
  });
}

function setParticipant() {
  const pid = document.getElementById('pid-input').value;
  fetch('/api/participant', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ participant: pid })
  })
  .then(() => {
    document.getElementById('pid-display').textContent = 'Participant: ' + pid;
    addLog('Participant set: ' + pid);
  });
}

function exportCSV() {
  const pid = document.getElementById('pid-input').value;
  window.location.href = '/api/export?participant=' + pid;
  addLog('Exported CSV for: ' + pid);
}

// ── SESSION LOG ───────────────────────────

function addLog(message, type='normal') {
  const log = document.getElementById('log-box');
  if (!log) return;
  const time = new Date().toLocaleTimeString();
  const entry = document.createElement('div');
  entry.className = 'log-entry ' + type;
  entry.textContent = '[' + time + '] ' + message;
  log.insertBefore(entry, log.firstChild);

  while (log.children.length > 50) {
    log.removeChild(log.lastChild);
  }
}