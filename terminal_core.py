# terminal_core.py (AI-ready)
import os
import shutil
import shlex
import datetime

try:
    import psutil
    HAS_PSUTIL = True
except:
    HAS_PSUTIL = False

# Optional color support
# Optional color support
try:
    from colorama import Fore, Style, init
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    # Fallback dummy color definitions
    class Dummy:
        RESET_ALL = ''
        RED = ''
        GREEN = ''
        YELLOW = ''
        CYAN = ''
        MAGENTA = ''
    Fore = Dummy()
    Style = Dummy()


class TerminalCore:
    def __init__(self, start_dir=None):
        self.cwd = os.path.abspath(start_dir or os.getcwd())
        self.history = []

    def _resolve(self, path):
        if not path:
            return self.cwd
        path = os.path.expanduser(path)
        if os.path.isabs(path):
            return os.path.abspath(path)
        return os.path.abspath(os.path.join(self.cwd, path))

    def _color(self, text, color):
        if HAS_COLOR:
            return f"{color}{text}{Style.RESET_ALL}"
        return text

    # --- File & dir commands ---
    def ls(self, path=None):
        p = self._resolve(path)
        try:
            items = sorted(os.listdir(p))
            return "\n".join(items) if items else "(empty)"
        except Exception as e:
            return self._color(f"ls: {e}", Fore.RED)

    def pwd(self):
        return self._color(self.cwd, Fore.CYAN)

    def cd(self, path):
        target = self._resolve(path) if path else os.path.expanduser("~")
        if not os.path.isdir(target):
            return self._color(f"cd: {path}: No such directory", Fore.RED)
        self.cwd = target
        return ""

    def mkdir(self, path):
        if not path:
            return self._color("mkdir: missing operand", Fore.RED)
        p = self._resolve(path)
        try:
            os.makedirs(p)
            return ""
        except Exception as e:
            return self._color(f"mkdir: {e}", Fore.RED)

    def touch(self, path):
        if not path:
            return self._color("touch: missing operand", Fore.RED)
        p = self._resolve(path)
        try:
            open(p, "a").close()
            return ""
        except Exception as e:
            return self._color(f"touch: {e}", Fore.RED)

    def rm(self, path, recursive=False):
        if not path:
            return self._color("rm: missing operand", Fore.RED)
        p = self._resolve(path)
        if not os.path.exists(p):
            return self._color(f"rm: {path}: No such file or directory", Fore.RED)
        try:
            if os.path.isdir(p) and not recursive:
                return self._color(f"rm: cannot remove '{path}': Is a directory (use rm -r)", Fore.RED)
            if os.path.isdir(p):
                shutil.rmtree(p)
            else:
                os.remove(p)
            return ""
        except Exception as e:
            return self._color(f"rm: {e}", Fore.RED)

    def mv(self, src, dst):
        if not src or not dst:
            return self._color("mv: missing operand", Fore.RED)
        s = self._resolve(src)
        d = self._resolve(dst)
        try:
            shutil.move(s, d)
            return ""
        except Exception as e:
            return self._color(f"mv: {e}", Fore.RED)

    def cp(self, src, dst):
        if not src or not dst:
            return self._color("cp: missing operand", Fore.RED)
        s = self._resolve(src)
        d = self._resolve(dst)
        try:
            if os.path.isdir(s):
                shutil.copytree(s, d)
            else:
                if os.path.isdir(d):
                    shutil.copy2(s, os.path.join(d, os.path.basename(s)))
                else:
                    shutil.copy2(s, d)
            return ""
        except Exception as e:
            return self._color(f"cp: {e}", Fore.RED)

    def cat(self, path):
        if not path:
            return self._color("cat: missing operand", Fore.RED)
        p = self._resolve(path)
        if not os.path.exists(p):
            return self._color(f"cat: {path}: No such file", Fore.RED)
        try:
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                return f.read() or "(empty file)"
        except Exception as e:
            return self._color(f"cat: {e}", Fore.RED)

    def monitor(self):
        if not HAS_PSUTIL:
            return self._color("monitor: psutil not installed", Fore.RED)
        cpu = psutil.cpu_percent(interval=0.5, percpu=True)
        mem = psutil.virtual_memory()
        out = [
            "CPU (per core %): " + ", ".join(str(x) for x in cpu),
            f"Memory: {mem.percent}% used ({mem.used//1024**2} MB / {mem.total//1024**2} MB)"
        ]
        return self._color("\n".join(out), Fore.MAGENTA)

    # --- Help & execute ---
    def help(self):
        cmds = [
            "Supported commands:",
            "  ls [path]        - list directory",
            "  pwd              - print current directory",
            "  cd <path>        - change directory",
            "  mkdir <name>     - create directory",
            "  touch <file>     - create empty file",
            "  rm [-r] <path>   - remove file or directory (-r for dir)",
            "  mv <src> <dst>   - move/rename",
            "  cp <src> <dst>   - copy (dir or file)",
            "  cat <file>       - print file contents",
            "  monitor          - cpu & memory (requires psutil)",
            "  history          - show command history",
            "  help             - show this help",
            "  exit / quit      - exit shell"
        ]
        return self._color("\n".join(cmds), Fore.YELLOW)

    def execute(self, raw_line):
        if not raw_line.strip():
            return ""
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.history.append(f"[{timestamp}] {raw_line}")
        parts = shlex.split(raw_line)
        cmd = parts[0]
        args = parts[1:]
        if cmd in ("exit", "quit"):
            return "__EXIT__"
        # dispatch commands
        if cmd == "ls": return self.ls(args[0] if args else None)
        if cmd == "pwd": return self.pwd()
        if cmd == "cd": return self.cd(args[0] if args else None)
        if cmd == "mkdir": return self.mkdir(args[0] if args else None)
        if cmd == "touch": return self.touch(args[0] if args else None)
        if cmd == "rm":
            recursive = False
            path_arg = None
            if args and args[0] == "-r":
                recursive = True
                path_arg = args[1] if len(args) > 1 else None
            else:
                path_arg = args[0] if args else None
            return self.rm(path_arg, recursive=recursive)
        if cmd == "mv": return self.mv(args[0] if len(args) > 0 else None, args[1] if len(args) > 1 else None)
        if cmd == "cp": return self.cp(args[0] if len(args) > 0 else None, args[1] if len(args) > 1 else None)
        if cmd == "cat": return self.cat(args[0] if args else None)
        if cmd == "monitor": return self.monitor()
        if cmd == "history": return "\n".join(self.history)
        if cmd == "help": return self.help()
        return self._color(f"Invalid command: {cmd} (type 'help' for list)", Fore.RED)
