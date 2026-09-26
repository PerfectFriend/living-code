#!/usr/bin/env python3
"""
Simple Dashboard for llama.cpp model management
Provides a web interface to load/unload models, check status, and generate text.
"""

import os
import json
import subprocess
import requests
import time
import sys
import signal
from pathlib import Path
from flask import Flask, render_template_string, request, jsonify

app = Flask(__name__)

MODELS_DIR = Path("/home/thomas/models/ollama_models")
LLAMA_SERVER = "/home/thomas/llama-b10470/llama-server"
SERVER_URL = "http://localhost:8080"

MODELS = {
    "qwen2.5-7b-instruct-q4_k_m": {
        "file": "qwen2.5-7b-instruct-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen2.5-7b-instruct-q8_0": {
        "file": "qwen2.5-7b-instruct-q8_0.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen2.5-7b": {
        "file": "qwen2.5-coder-7b-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen2.5-14b": {
        "file": "qwen2.5-14b-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen2.5-7b-coder": {
        "file": "qwen2.5-coder-7b-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "deepseek-coder-16b": {
        "file": "deepseek-coder-v2-16b-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "gemma4-26b": {
        "file": "gemma4-26b-q4_k_m.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen3.8-27b": {
        "file": "qwen3.8-27b-q2_k.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
    "qwen3-6-27b": {
        "file": "Qwen3.6-27B-Fable-Fus-711-UnHeretic-NM-DAU-NEO-MAX-NEO-IQ2_M.gguf",
        "ctx": 65536,
        "ngl": 99,
    },
}


class ModelManager:
    def __init__(self):
        self.current_model = None
        self.server_process = None

    def get_model_path(self, model_name):
        if model_name not in MODELS:
            raise ValueError(f"Unknown model: {model_name}")
        return MODELS_DIR / MODELS[model_name]['file']

    def is_server_running(self):
        try:
            resp = requests.get(f"{SERVER_URL}/health", timeout=2)
            return resp.status_code == 200
        except:
            return False

    def start_server(self, model_name):
        if self.is_server_running():
            self.stop_server()
            time.sleep(2)  # даем время на завершение

        model_config = MODELS[model_name]
        model_path = self.get_model_path(model_name)

        if not model_path.exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")

        cmd = [
            LLAMA_SERVER,
            "-m", str(model_path),
            "-ngl", str(model_config['ngl']),
            "-c", str(model_config['ctx']),
            "--port", "8080",
            "--host", "0.0.0.0",
        ]

        env = os.environ.copy()
        env["HIP_VISIBLE_DEVICES"] = "0"

        self.server_process = subprocess.Popen(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )

        for _ in range(30):
            try:
                resp = requests.get(f"{SERVER_URL}/health", timeout=2)
                if resp.status_code == 200:
                    break
            except:
                pass
            time.sleep(1)
        else:
            self.stop_server()
            raise RuntimeError("Server failed to start")

        self.current_model = model_name
        return f"Server started with model: {model_name}"

    def stop_server(self):
        if self.server_process:
            self.server_process.terminate()
            try:
                self.server_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.server_process.kill()
            self.server_process = None
        self.current_model = None
        return "Server stopped"

    def switch_model(self, model_name):
        if self.current_model == model_name:
            return f"Model {model_name} already loaded"
        self.start_server(model_name)
        return f"Switched to model: {model_name}"

    def generate(self, prompt, n_predict=512, temperature=0.3):
        if not self.is_server_running():
            raise RuntimeError("Server is not running")
        # No system prompt to avoid looping; let the model follow the prompt directly
        full_prompt = prompt
        resp = requests.post(
            f"{SERVER_URL}/completion",
            json={
                "prompt": full_prompt,
                "n_predict": n_predict,
                "temperature": temperature,
                "stream": False
            },
            timeout=60
        )
        return resp.json()["content"]


manager = ModelManager()


def signal_handler(sig, frame):
    print('Shutting down gracefully...')
    manager.stop_server()
    sys.exit(0)


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


@app.route('/')
def index():
    # Отдаём шаблон с передачей переменной models
    return render_template_string(HTML_TEMPLATE, models=MODELS)


@app.route('/status')
def status():
    is_running = manager.is_server_running()
    return jsonify({
        'server_running': is_running,
        'current_model': manager.current_model if is_running else None
    })


@app.route('/load', methods=['POST'])
def load_model():
    data = request.get_json()
    model_name = data.get('model')
    if not model_name:
        return jsonify({'error': 'Model name required'}), 400
    try:
        message = manager.start_server(model_name)
        return jsonify({'message': message})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/unload', methods=['POST'])
def unload_model():
    try:
        message = manager.stop_server()
        return jsonify({'message': message})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/switch', methods=['POST'])
def switch_model():
    data = request.get_json()
    model_name = data.get('model')
    if not model_name:
        return jsonify({'error': 'Model name required'}), 400
    try:
        message = manager.switch_model(model_name)
        return jsonify({'message': message})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/generate', methods=['POST'])
def generate():
    data = request.get_json()
    prompt = data.get('prompt')
    n_predict = data.get('n_predict', 512)
    temperature = data.get('temperature', 0.3)
    if not prompt:
        return jsonify({'error': 'Prompt required'}), 400
    try:
        content = manager.generate(prompt, n_predict, temperature)
        return jsonify({'content': content})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ---- HTML шаблон (Jinja) -------------------------------------------------
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Llama.cpp Dashboard</title>
    <meta charset="utf-8">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .status { padding: 10px; margin: 10px 0; border-radius: 5px; }
        .status.running { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .status.stopped { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .btn { padding: 8px 16px; margin: 5px; background: #007bff; color: white; border: none; border-radius: 4px; cursor: pointer; }
        .btn:hover { background: #0056b3; }
        .btn-danger { background: #dc3545; }
        .btn-danger:hover { background: #c82333; }
        .btn-success { background: #28a745; }
        .btn-success:hover { background: #218838; }
        .result { margin: 10px 0; padding: 10px; border: 1px solid #ccc; min-height: 50px; background: #f9f9f9; }
        .loading { color: #6c757d; font-style: italic; }
        input, select { padding: 8px; margin: 5px; width: 200px; }
    </style>
</head>
<body>
    <h1>Llama.cpp Model Dashboard</h1>

    <div id="status" class="status">Загрузка...</div>

    <div>
        <label>Модель: </label>
        <select id="model-select">
            {% for model_id, model_info in models.items() %}
            <option value="{{ model_id }}">{{ model_id }}</option>
            {% endfor %}
        </select>
        <button class="btn btn-success" onclick="loadModel()">Загрузить</button>
        <button class="btn btn-danger" onclick="unloadModel()">Выгрузить</button>
        <button class="btn" onclick="switchModel()">Переключить</button>
        <button class="btn" onclick="refreshStatus()">Статус</button>
    </div>

    <div>
        <label>Промпт: </label>
        <textarea id="placeholder" placeholder="Введите текст..." rows="4" style="width:100%; max-width:600px; min-height:80px;"></textarea>
        <label>Макс. токенов: <input type="number" id="n-predict" value="512" min="1" max="4096" style="width:80px;"></label>
        <label>Температура: <input type="number" id="temperature" value="0.3" step="0.1" min="0" max="2" style="width:60px;"></label>
        <button class="btn btn-primary" onclick="generateText()">Сгенерировать</button>
    </div>

    <div class="result" id="result">
        Ожидание результата...
    </div>

    <div id="loading" class="loading" style="display:none;">Обработка...</div>

    <script>
        function updateStatus() {
            fetch('/status')
                .then(r => r.json())
                .then(data => {
                    const div = document.getElementById('status');
                    if (data.server_running) {
                        div.className = 'status running';
                        div.textContent = `Сервер запущен с моделью: ${data.current_model || 'Неизвестно'}`;
                    } else {
                        div.className = 'status stopped';
                        div.textContent = 'Сервер остановлен';
                    }
                })
                .catch(e => {
                    const div = document.getElementById('status');
                    div.className = 'status stopped';
                    div.textContent = 'Ошибка подключения';
                });
        }

        function loadModel() {
            const modelId = document.getElementById('model-select').value;
            showLoading();
            fetch('/load', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({model:modelId})})
                .then(r => r.json())
                .then(data => {
                    hideLoading();
                    alert(data.message || 'ОК');
                    updateStatus();
                })
                .catch(e => {
                    hideLoading();
                    alert('Ошибка: ' + e);
                });
        }

        function unloadModel() {
            showLoading();
            fetch('/unload', {method:'POST'})
                .then(r => r.json())
                .then(data => {
                    hideLoading();
                    alert(data.message || 'ОК');
                    updateStatus();
                })
                .catch(e => {
                    hideLoading();
                    alert('Ошибка: ' + e);
                });
        }

        function switchModel() {
            const modelId = document.getElementById('model-select').value;
            showLoading();
            fetch('/switch', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({model:modelId})})
                .then(r => r.json())
                .then(data => {
                    hideLoading();
                    alert(data.message || 'ОК');
                    updateStatus();
                })
                .catch(e => {
                    hideLoading();
                    alert('Ошибка: ' + e);
                });
        }

        function generateText() {
            const prompt = document.getElementById('placeholder').value.trim();
            if (!prompt) {
                alert('Введите промпт');
                return;
            }
            const nPredict = parseInt(document.getElementById('n-predict').value);
            const temperature = parseFloat(document.getElementById('temperature').value);
            showLoading();
            fetch('/generate', {
                method:'POST',
                headers:{'Content-Type':'application/json'},
                body:JSON.stringify({prompt:prompt, n_predict:nPredict, temperature:temperature})
            })
            .then(r => r.json())
            .then(data => {
                hideLoading();
                if (data.error) {
                    alert('Ошибка генерации: ' + data.error);
                } else {
                    const resultDiv = document.getElementById('result');
                    resultDiv.textContent = data.content;
                }
            })
            .catch(e => {
                hideLoading();
                alert('Ошибка: ' + e);
            });
        }

        function showLoading() {
            document.getElementById('loading').style.display = 'block';
        }

        function hideLoading() {
            document.getElementById('loading').style.display = 'none';
        }

        // Инициализация после загрузки DOM
        document.addEventListener('DOMContentLoaded', function() {
            updateStatus();
            setInterval(updateStatus, 5000);
        });
    </script>
</body>
</html>
'''


if __name__ == '__main__':
    # Если сервер еще не запущен – стартуем с первой модели из списка
    if not manager.is_server_running():
        try:
            first_model = list(MODELS.keys())[0]
            manager.start_server(first_model)
            print(f"Started server with default model: {first_model}")
        except Exception as e:
            print(f"Could not start default server: {e}")
            print("Dashboard will still work, but you'll need to start a model manually")
    app.run(host='0.0.0.0', port=5000, debug=False)