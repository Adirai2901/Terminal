# app.py
from flask import Flask, request, jsonify, render_template_string
from terminal_core import TerminalCore
import os

# Allowed commands (optional reference)
ALLOWED_COMMANDS = ["ls","cd","pwd","mkdir","rm","mv","cp","cat","monitor","history","help"]

# Workspace folder (sandbox)
BASE_DIR = os.path.abspath(os.path.join(os.getcwd(), "workspace"))
os.makedirs(BASE_DIR, exist_ok=True)

class WebTerminal(TerminalCore):
    def __init__(self, base_dir):
        super().__init__(start_dir=base_dir)
        self.base_dir = base_dir

    def _resolve(self, path):
        candidate = super()._resolve(path)
        if not os.path.commonpath([self.base_dir, candidate]).startswith(self.base_dir):
            raise ValueError("Access denied: path outside workspace")
        return candidate

# Flask app
app = Flask(__name__)
term = WebTerminal(BASE_DIR)

# Web UI template
TEMPLATE = """
<!doctype html>
<title>CodeMate Mini Terminal</title>
<style>
body { font-family: Arial; background:#0f172a; color:#e6eef8; padding: 20px; }
#out { white-space: pre-wrap; background:#071029; padding:10px; border-radius:6px; min-height:300px; }
input { width: 80%; padding: 8px; border-radius:4px; border: none; }
button { padding:8px 12px; border-radius:4px; }
.container{max-width:900px;margin:auto}
</style>
<div class="container">
<h2>CodeMate Mini Terminal</h2>
<div id="out">Welcome. Workspace: {{workspace}}</div>
<br>
<input id="cmd" placeholder="Type command (e.g., ls, pwd, help)" />
<button onclick="run()">Run</button>
<script>
async function run(){
  const cmd = document.getElementById('cmd').value;
  const res = await fetch('/api/exec', {
    method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({cmd})
  });
  const j = await res.json();
  const out = document.getElementById('out');
  out.textContent += "\\n$ " + cmd + "\\n" + j.output + "\\n";
  window.scrollTo(0, document.body.scrollHeight);
  document.getElementById('cmd').value='';
}
</script>
</div>
"""

@app.route("/")
def index():
    return render_template_string(TEMPLATE, workspace=BASE_DIR)

@app.route("/api/exec", methods=["POST"])
def exec_cmd():
    data = request.get_json() or {}
    user_input = data.get("cmd", "")
    try:
        out = term.execute(user_input)
        if out == "__EXIT__":
            return jsonify({"output":"(exit requested)"}), 200
        # if command returned nothing (like mkdir, cd, touch), show success message
        if out.strip() == "":
            out = "Command executed successfully."
        return jsonify({"output": out}), 200
    except Exception as e:
        return jsonify({"output": f"Error: {e}"}), 200

if __name__ == "__main__":
    app.run(debug=True)
