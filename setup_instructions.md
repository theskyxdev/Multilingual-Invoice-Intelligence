# How to activate the project environment

## First time setup

1. Make sure Python 3.11 is installed:
   ```powershell
   py -3.11 --version
   ```
   If this fails, install Python 3.11 from https://www.python.org/downloads/release/python-3119/
   See `.agents/tasks/python311_install_guide.md` for detailed steps.

2. From the project folder, create the virtual environment:
   ```powershell
   py -3.11 -m venv venv
   ```

3. Install packages (warning: ~700 MB download for PaddlePaddle):
   ```powershell
   .\venv\Scripts\pip.exe install -r evaluation\requirements.txt
   ```

## Every time you work on this project

Activate the virtual environment:
```powershell
.\venv\Scripts\Activate.ps1
```

Then run scripts normally:
```powershell
python evaluation/test_paddleocr.py
```

## Deactivate when done
```powershell
deactivate
```

## Notes

- The `venv` folder is excluded from git (listed in `.gitignore`).
- Python 3.11 is required. Python 3.12 and 3.13 are **not** compatible with PaddlePaddle 2.6.0.
- If you see PowerShell execution policy errors when activating, run:
  ```powershell
  Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
  ```
