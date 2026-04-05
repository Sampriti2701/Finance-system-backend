import sys
import os
import traceback
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

# Ensure root is in sys path so `app` can be imported
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

app = FastAPI()

try:
    from app.main import app as real_app
    app = real_app
except Exception as e:
    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE"])
    async def catch_all(full_path: str):
        return PlainTextResponse(f"Initialization Error:\n{traceback.format_exc()}", status_code=500)
    
    @app.api_route("/", methods=["GET", "POST", "PUT", "DELETE"])
    async def catch_root():
        return PlainTextResponse(f"Initialization Error:\n{traceback.format_exc()}", status_code=500)
