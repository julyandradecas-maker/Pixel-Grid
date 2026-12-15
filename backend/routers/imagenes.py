from typing import Annotated
from fastapi import APIRouter, Form, UploadFile, status
from db import SessionDep
from models import TipoReaccion
from schemas import Descripcion, ImagenActualizar, ImagenLeer, Reacciones, ReporteCrear, ReporteLeer, Titulo
from services import imagenes
from services.seguridad import AdminActual, UsuarioActual

router = APIRouter(prefix="/imagenes", tags=["Imágenes"])


@router.post("", response_model=ImagenLeer, status_code=status.HTTP_201_CREATED)
def registrar_imagen(
    session: SessionDep,
    usuario: UsuarioActual,
    titulo: Annotated[Titulo, Form()],
    categoria_id: Annotated[int, Form()],
    archivo: UploadFile,
    descripcion: Annotated[Descripcion | None, Form()] = None,
    permite_guardar: Annotated[bool, Form()] = False,
):
    assert usuario.id is not None 
    return imagenes.crear(session, titulo, descripcion, categoria_id, usuario.id, archivo, permite_guardar)


@router.get("", response_model=list[ImagenLeer])
def consultar_imagenes(
    session: SessionDep,
    categoria_id: int | None = None,
    usuario_id: int | None = None,
):
    return imagenes.listar(session, categoria_id, usuario_id)


@router.get("/guardadas", response_model=list[ImagenLeer])
def consultar_guardadas(session: SessionDep, usuario: UsuarioActual):
    return imagenes.guardadas(session, usuario)


@router.get("/reportes", response_model=list[ReporteLeer])
def consultar_reportes(session: SessionDep, _: AdminActual):
    return imagenes.reportes(session)


@router.get("/{imagen_id}", response_model=ImagenLeer)
def consultar_imagen(imagen_id: int, session: SessionDep):
    return imagenes.obtener(session, imagen_id)


@router.put("/{imagen_id}", response_model=ImagenLeer)
def actualizar_imagen(imagen_id: int, datos: ImagenActualizar, session: SessionDep, usuario: UsuarioActual):
    return imagenes.actualizar(session, imagen_id, datos, usuario)


@router.delete("/{imagen_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_imagen(imagen_id: int, session: SessionDep, usuario: UsuarioActual):
    imagenes.eliminar(session, imagen_id, usuario)


@router.get("/{imagen_id}/reacciones", response_model=Reacciones)
def consultar_reacciones(imagen_id: int, session: SessionDep, usuario: UsuarioActual):
    return imagenes.reacciones(session, imagen_id, usuario)


@router.put("/{imagen_id}/reacciones/{tipo}", response_model=Reacciones)
def agregar_reaccion(imagen_id: int, tipo: TipoReaccion, session: SessionDep, usuario: UsuarioActual):
    return imagenes.reaccionar(session, imagen_id, tipo, usuario, activa=True)


@router.delete("/{imagen_id}/reacciones/{tipo}", response_model=Reacciones)
def quitar_reaccion(imagen_id: int, tipo: TipoReaccion, session: SessionDep, usuario: UsuarioActual):
    return imagenes.reaccionar(session, imagen_id, tipo, usuario, activa=False)


@router.post("/{imagen_id}/reportes", status_code=status.HTTP_204_NO_CONTENT)
def reportar_imagen(imagen_id: int, datos: ReporteCrear, session: SessionDep, usuario: UsuarioActual):
    imagenes.reportar(session, imagen_id, datos, usuario)


@router.delete("/{imagen_id}/reportes", status_code=status.HTTP_204_NO_CONTENT)
def descartar_reportes(imagen_id: int, session: SessionDep, admin: AdminActual):
    imagenes.descartar_reportes(session, imagen_id, admin)
