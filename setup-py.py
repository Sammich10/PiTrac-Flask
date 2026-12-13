# Python setup script for the project. Creates python virtual environment and installs dependencies.

import os
import subprocess

# If an argument is provided, use it as the virtual environment path
import sys
if len(sys.argv) > 1:
    VENV_PATH = sys.argv[1]
else:
    VENV_PATH = './venv'

# Create virtual environment if it doesn't exist
if not os.path.exists(VENV_PATH):
    subprocess.run(['python3', '-m', 'venv', VENV_PATH])

# Install dependencies
subprocess.run([f'{VENV_PATH}/bin/pip', 'install', '-r', 'requirements.txt'])

print("Setup complete. Virtual environment created and dependencies installed.")
print("")
print(f"To activate the virtual environment, run: source {VENV_PATH}/bin/activate")
print(f"On Windows, run: {VENV_PATH}\\Scripts\\activate")
print(f"To deactivate the virtual environment, run: deactivate")