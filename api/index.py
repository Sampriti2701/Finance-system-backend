import sys
import traceback
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse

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
