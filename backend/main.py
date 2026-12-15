from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlmodel import Session, SQLModel

from config import CARPETA_BASE, ORIGENES_PERMITIDOS
from db import engine, migrar
from routers import auditoria, categorias, imagenes, usuarios
from services.auditoria import IP_ACTUAL
from services.categorias import crear_iniciales


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)
    migrar()
    with Session(engine) as session:
        crear_iniciales(session)
    yield


app = FastAPI(
    title="Galería Cloud Segura",
    description="API para gestionar las imágenes, usuarios y categorías de PixelGrid.",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGENES_PERMITIDOS,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
    allow_credentials=True,
    allow_private_network=True,
)


@app.middleware("http")
async def proteger(request: Request, call_next):
    # CloudFront agrega la IP real al final de X-Forwarded-For y el puerto 8000 solo acepta a CloudFront.
    reenviada = request.headers.get("x-forwarded-for", "").split(",")[-1].strip()
    IP_ACTUAL.set(reenviada or (request.client.host if request.client else None))
    origen = request.headers.get("origin")
    propio = f"{request.url.scheme}://{request.url.netloc}"
    if request.method in ("POST", "PUT", "DELETE") and origen and origen not in (*ORIGENES_PERMITIDOS, propio):
        return JSONResponse({"detail": "Origen no permitido"}, status.HTTP_403_FORBIDDEN)
    respuesta = await call_next(request)
    if not request.url.path.startswith(("/docs", "/redoc")):
        respuesta.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    # En localhost no: el navegador forzaría HTTPS durante un año en todos tus proyectos locales.
    if request.url.scheme == "https" and request.url.hostname not in ("localhost", "127.0.0.1", "::1"):
        respuesta.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return respuesta

@app.exception_handler(OverflowError)
async def id_demasiado_grande(request: Request, error: OverflowError):
    return JSONResponse({"detail": "No encontrado"}, status.HTTP_404_NOT_FOUND)


app.include_router(imagenes.router, prefix="/api")
app.include_router(usuarios.router, prefix="/api")
app.include_router(categorias.router, prefix="/api")
app.include_router(auditoria.router, prefix="/api")


if __name__ == "__main__":
    import uvicorn

    certificados = CARPETA_BASE / "certs"
    uvicorn.run("main:app", app_dir=str(CARPETA_BASE), port=8000, reload=True,
                ssl_certfile=certificados / "localhost.pem", ssl_keyfile=certificados / "localhost-key.pem")
