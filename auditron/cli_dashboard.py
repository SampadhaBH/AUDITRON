import subprocess
import sys
import os


def main():
    """Launches the Auditron Streamlit Dashboard."""
    app_path = os.path.join(os.path.dirname(__file__), "app.py")

    if not os.path.exists(app_path):
        print("❌ Could not find app.py inside the auditron package.")
        sys.exit(1)

    print("🚀 Launching Auditron Dashboard...\n")
    subprocess.run([sys.executable, "-m", "streamlit", "run", app_path])


if __name__ == "__main__":
    main()
