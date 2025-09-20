# terminal_cli.py
from terminal_core import TerminalCore

def main():
    t = TerminalCore()
    print("Welcome to the terminal!")
    print("Type 'help' for commands. 'exit' to quit.")
    
    while True:
        try:
            prompt = f"codemate-shell:{t.pwd()}$ "
            raw = input(prompt)
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break
        
        result = t.execute(raw)
        
        if result == "__EXIT__":
            print("Bye.")
            break
        if result:
            print(result)

if __name__ == "__main__":
    main()
