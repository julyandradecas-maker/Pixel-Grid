from fastapi import APIRouter, Request, Response, status

from db import SessionDep
from schemas import Credenciales, UsuarioActualizar, UsuarioCrear, UsuarioLeer
from services import seguridad, usuarios
from services.seguridad import AdminActual, TokenSesion, UsuarioActual

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.post("", response_model=UsuarioLeer, status_code=status.HTTP_201_CREATED)
def registrar_usuario(datos: UsuarioCrear, session: SessionDep):
    return usuarios.crear(session, datos)


@router.post("/login", response_model=UsuarioLeer)
def iniciar_sesion(datos: Credenciales, session: SessionDep, request: Request, response: Response):
    usuario, token = usuarios.iniciar_sesion(session, datos)
    duracion = int(seguridad.DURACION_SESION.total_seconds()) if datos.recordar else None
    seguridad.poner_cookie(request, response, token, duracion)
    return usuario


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def cerrar_sesion(session: SessionDep, token: TokenSesion, request: Request, response: Response):
    seguridad.cerrar_sesion(session, token)
    seguridad.poner_cookie(request, response, "", max_age=0)


@router.get("", response_model=list[UsuarioLeer])
def consultar_usuarios(session: SessionDep, _: AdminActual):
    return usuarios.listar(session)


@router.get("/{usuario_id}", response_model=UsuarioLeer)
def consultar_usuario(usuario_id: int, session: SessionDep, quien: UsuarioActual):
    seguridad.exigir_dueno_o_admin(quien, usuario_id)
    return usuarios.obtener(session, usuario_id)


@router.put("/{usuario_id}", response_model=UsuarioLeer)
def actualizar_usuario(usuario_id: int, datos: UsuarioActualizar, session: SessionDep, quien: UsuarioActual):
    return usuarios.actualizar(session, usuario_id, datos, quien)


@router.delete("/{usuario_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_usuario(usuario_id: int, session: SessionDep, quien: UsuarioActual):
    usuarios.eliminar(session, usuario_id, quien)
