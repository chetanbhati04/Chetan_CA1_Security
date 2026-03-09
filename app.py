import json
import subprocess
import datetime
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)
AUDIT_LOG = '/logs/audit.log'
OLLAMA_URL = 'http://ollama-llm:11434'

ALLOWED_ACTIONS = {
    'disable_account': 'echo SIMULATED disable_account for {user}',
    'block_ip': 'echo SIMULATED block_ip for {ip}',
}

def audit(action, result, alert_id):
    entry = {
        'ts': datetime.datetime.utcnow().isoformat(),
        'action': action,
        'result': result,
        'alert_id': alert_id
    }
    with open(AUDIT_LOG, 'a') as f:
        f.write(json.dumps(entry) + '\n')

def ai_summarise(alert):
    try:
        payload = {
            'model': 'tinyllama',
            'prompt': 'Summarise this security alert in 2 sentences: ' + alert,
            'stream': False
        }
        resp = requests.post(OLLAMA_URL + '/api/generate', json=payload, timeout=60)
        return resp.json().get('response', 'Summary unavailable')
    except Exception as e:
        return 'AI summary unavailable'

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@app.route('/remediate', methods=['POST'])
def remediate():
    data = request.json
    action = data.get('action')
    params = data.get('params', {})
    alert_id = data.get('alert_id', 'unknown')
    alert_text = data.get('alert_text', 'No alert text')
    summary = ai_summarise(alert_text)
    if action not in ALLOWED_ACTIONS:
        audit(action, 'DENIED', alert_id)
        return jsonify({'status': 'denied', 'summary': summary}), 403
    cmd = ALLOWED_ACTIONS[action].format(**params)
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    audit(action, result.returncode, alert_id)
    return jsonify({'status': 'executed', 'summary': summary, 'exit_code': result.returncode})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
