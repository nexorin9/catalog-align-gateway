"""API鉴权中间件占位 stub"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse


class AuthMiddleware(BaseHTTPMiddleware):
    """
    API鉴权中间件 stub。
    支持 'api_key' 或 'jwt' 模式。
    生产环境请替换为真实鉴权逻辑。
    """

    def __init__(self, app, auth_type: str = "api_key"):
        super().__init__(app)
        self._auth_type = auth_type

    async def dispatch(self, request: Request, call_next):
        # Skip auth for docs and health endpoints
        if request.url.path in ("/docs", "/redoc", "/openapi.json", "/health", "/ready"):
            return await call_next(request)

        if self._auth_type == "api_key":
            api_key = request.headers.get("X-API-Key")
            if not api_key:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Missing X-API-Key header. Set API_KEY in .env for production."},
                )
        elif self._auth_type == "jwt":
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Missing Bearer token. Set JWT_SECRET in .env for production."},
                )
        return await call_next(request)