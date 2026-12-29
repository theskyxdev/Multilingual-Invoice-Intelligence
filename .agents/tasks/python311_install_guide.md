# Python 3.11 Installation Guide (Windows)

## Why Python 3.11?

PaddlePaddle 2.6.0 (required by PaddleOCR 2.7.3) only supports Python 3.8 through 3.11.
Python 3.13 is installed on this machine, but it is incompatible. You must install Python 3.11
alongside your existing Python 3.13 — both can coexist using the Windows Python Launcher (`py`).

## Installation Steps

### 1. Download Python 3.11.9

Go to: https://www.python.org/downloads/release/python-3119/

Scroll to "Files" at the bottom of the page and download:
- **Windows installer (64-bit)**: `python-3.11.9-amd64.exe`

### 2. Run the installer

- Double-click `python-3.11.9-amd64.exe`
- **Important**: Check "Add Python 3.11 to PATH"
- Click "Customize installation"
- Leave all optional features checked
- On the Advanced Options screen, also check:
  - "Install for all users" (optional, but recommended)
  - "Add Python to environment variables"
- Click "Install"

### 3. Verify the installation

Open a new PowerShell window (important — close old ones first) and run:

```powershell
py --list
```

You should see both versions listed:
```
 -V:3.13 *        Python 3.13 (64-bit)
 -V:3.11          Python 3.11 (64-bit)
```

Then confirm:
```powershell
py -3.11 --version
```
Expected: `Python 3.11.9`

### 4. Continue the project setup

After Python 3.11 is installed, re-run the workflow step or follow these commands:

```powershell
# From the project folder
cd "c:\Users\asus\OneDrive\Desktop\inovice"

# Create the virtual environment with Python 3.11
py -3.11 -m venv venv

# Verify it was created
Test-Path venv\Scripts\python.exe

# Upgrade pip
.\venv\Scripts\python.exe -m pip install --upgrade pip

# Install dependencies (warning: ~700 MB download for PaddlePaddle)
.\venv\Scripts\pip.exe install -r evaluation\requirements.txt

# Test that PaddleOCR imports correctly
.\venv\Scripts\python.exe -c "from paddleocr import PaddleOCR; print('PaddleOCR import OK')"

# Run the Stage 0 OCR test
.\venv\Scripts\python.exe evaluation\test_paddleocr.py
```

### 5. If you see DLL errors after installing packages

PaddlePaddle on Windows requires the Visual C++ Redistributable 2015-2022. Download and install:
https://aka.ms/vs/17/release/vc_redist.x64.exe

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `py -3.11` still not found after install | Close all PowerShell windows and open a fresh one |
| `py --list` shows only 3.13 | Re-run installer, ensure "Add to PATH" was checked |
| PaddlePaddle install fails with "No matching distribution" | Confirm `py -3.11 --version` shows 3.11.x, not 3.12/3.13 |
| DLL load failed for `paddle_inference.dll` | Install Visual C++ Redistributable from the link above |
| Download hangs at paddlepaddle | The package is ~700 MB; allow 10-20 minutes on a slow connection |

## Current machine state

- Python 3.13 (64-bit): **installed** ✓  
- Python 3.11: **not installed** — install using steps above  
- Workspace: `c:\Users\asus\OneDrive\Desktop\inovice`
