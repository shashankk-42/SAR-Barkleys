"""
Quick Start Script

Starts both the FastAPI backend and Streamlit frontend.
For development use - production should use Docker Compose.
"""
import subprocess
import sys
import os
import time
import signal

# Ensure we're in the project root
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# Set PYTHONPATH
os.environ["PYTHONPATH"] = os.getcwd()
os.environ["APP_ENV"] = "development"


def main():
    print("=" * 60)
    print("  SAR Narrative Generator - Development Server")
    print("=" * 60)
    print()

    # Copy .env.example to .env if not exists
    if not os.path.exists(".env"):
        if os.path.exists(".env.example"):
            import shutil
            shutil.copy(".env.example", ".env")
            print("✅ Created .env from .env.example")

    # Start FastAPI backend
    print("🚀 Starting FastAPI backend on http://localhost:8000")
    api_process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api.main:app",
         "--host", "0.0.0.0", "--port", "8000", "--reload"],
        env={**os.environ},
    )

    # Wait for API to start
    time.sleep(3)

    # Start Streamlit frontend
    print("🖥️  Starting Streamlit frontend on http://localhost:8501")
    streamlit_process = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
         "--server.port", "8501", "--server.headless", "true"],
        env={**os.environ},
    )

    print()
    print("=" * 60)
    print("  ✅ Both services started!")
    print("  📡 API:      http://localhost:8000")
    print("  📡 API Docs: http://localhost:8000/docs")
    print("  🖥️  Frontend: http://localhost:8501")
    print()
    print("  Press Ctrl+C to stop both services")
    print("=" * 60)

    try:
        api_process.wait()
    except KeyboardInterrupt:
        print("\n🛑 Shutting down...")
        api_process.terminate()
        streamlit_process.terminate()
        api_process.wait()
        streamlit_process.wait()
        print("✅ All services stopped.")


if __name__ == "__main__":
    main()
