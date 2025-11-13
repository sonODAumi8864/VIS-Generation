
from flask import Flask, request, jsonify
import os
import json

app = Flask(__name__)
LAYOUT_DIR = os.path.join(os.path.dirname(__file__), 'layouts')
os.makedirs(LAYOUT_DIR, exist_ok=True)

@app.route('/api/save_layout', methods=['POST'])
def save_layout():
    data = request.get_json()
    filename = data.get('filename', 'user_layout.json')
    layout = data.get('layout')
    if not layout:
        return jsonify({'status': 'error', 'msg': 'No layout data'}), 400
    filepath = os.path.join(LAYOUT_DIR, filename)
    try:
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(layout, f, ensure_ascii=False, indent=2)
        return jsonify({'status': 'success', 'msg': f'Saved to {filepath}'})
    except Exception as e:
        return jsonify({'status': 'error', 'msg': str(e)}), 500

@app.route('/api/get_layout', methods=['GET'])
def get_layout():
    filename = request.args.get('filename', 'user_layout.json')
    filepath = os.path.join(LAYOUT_DIR, filename)
    if not os.path.exists(filepath):
        return jsonify({'status': 'error', 'msg': '布局文件不存在'}), 404
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            layout = json.load(f)
        return jsonify({'status': 'success', 'layout': layout})
    except Exception as e:
        return jsonify({'status': 'error', 'msg': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)
