"""Run backend server natively without Docker."""
import sys
import os

venv_site = r'C:\Users\harin\Downloads\sub-category\sub-category\ai-medical-diagnosis\backend\venv\Lib\site-packages'
if venv_site not in sys.path:
    sys.path.insert(0, venv_site)

backend_dir = r'C:\Users\harin\Downloads\sub-category\sub-category\ai-medical-diagnosis\backend'
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

os.chdir(backend_dir)

import uvicorn

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=False)
