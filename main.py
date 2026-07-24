import sys
import os

# Add root directory to sys.path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    if "--cli" in sys.argv:
        from cli import run_cli
        run_cli()
    else:
        from ui.app import App
        app = App()
        app.mainloop()

if __name__ == "__main__":
    main()
