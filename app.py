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
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>AI CodeMate Terminal</title>
  <script src="https://cdn.tailwindcss.com"></script>
  <style>
    body { background-color: #0f172a; color: #e6eef8; font-family: monospace; }
    #out { white-space: pre-wrap; background: #071029; padding: 12px; border-radius: 8px; height: 400px; overflow-y: auto; }
    input:focus { outline: none; }
  </style>
</head>
<body class="flex flex-col items-center justify-start min-h-screen p-6">
  <div class="w-full max-w-3xl">
    <h1 class="text-2xl font-bold mb-4 text-teal-400">AI-powered CodeMate Terminal</h1>
    <div id="out">Welcome. Workspace: {{workspace}}</div>
    <div class="flex mt-4 gap-2">
      <input id="cmd" class="flex-1 px-3 py-2 rounded bg-gray-800 text-white" placeholder="Type command or English instruction"/>
      <button onclick="run()" class="bg-teal-500 hover:bg-teal-600 px-4 py-2 rounded font-semibold">Run</button>
      <button onclick="clearOut()" class="bg-red-500 hover:bg-red-600 px-4 py-2 rounded font-semibold">Clear</button>
    </div>
  </div>

  <script>
    const out = document.getElementById('out');
    const cmdInput = document.getElementById('cmd');
    let history = [];
    let pointer = -1;

    cmdInput.addEventListener("keydown", async (e) => {
      if(e.key === "Enter") {
        await run();
      }
      if(e.key === "ArrowUp") {
        pointer = Math.min(pointer + 1, history.length - 1);
        cmdInput.value = history[history.length - 1 - pointer] || '';
      }
      if(e.key === "ArrowDown") {
        pointer = Math.max(pointer - 1, -1);
        cmdInput.value = pointer >= 0 ? history[history.length - 1 - pointer] : '';
      }
    });

    async function run(){
      const cmd = cmdInput.value.trim();
      if(!cmd) return;
      history.push(cmd);
      pointer = -1;

      const res = await fetch('/api/exec', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({cmd})
      });
      const j = await res.json();
      const colorizedOutput = j.output.includes("Error") 
        ? `\\x1b[31m${j.output}\\x1b[0m` 
        : j.output;

      out.textContent += "\\n$ " + cmd + "\\n" + colorizedOutput + "\\n";
      out.scrollTop = out.scrollHeight;
      cmdInput.value = '';
    }

    function clearOut(){
      out.textContent = "";
    }
  </script>
</body>
</html>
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
