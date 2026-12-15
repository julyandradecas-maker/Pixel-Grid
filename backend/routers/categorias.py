from fastapi import APIRouter, status
from db import SessionDep
from schemas import CategoriaActualizar, CategoriaCrear, CategoriaLeer
from services import auditoria, categorias
from services.seguridad import AdminActual

router = APIRouter(prefix="/categorias", tags=["Categorías"])


@router.post("", response_model=CategoriaLeer, status_code=status.HTTP_201_CREATED)
def registrar_categoria(datos: CategoriaCrear, session: SessionDep, admin: AdminActual):
    categoria = categorias.crear(session, datos)
    auditoria.registrar(session, "categoria_creada", admin.correo, categoria.nombre)
    return categoria


@router.get("", response_model=list[CategoriaLeer])
def consultar_categorias(session: SessionDep):
    return categorias.listar(session)


@router.put("/{categoria_id}", response_model=CategoriaLeer)
def actualizar_categoria(categoria_id: int, datos: CategoriaActualizar, session: SessionDep, admin: AdminActual):
    categoria = categorias.actualizar(session, categoria_id, datos)
    auditoria.registrar(session, "categoria_editada", admin.correo, categoria.nombre)
    return categoria


@router.delete("/{categoria_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_categoria(categoria_id: int, session: SessionDep, admin: AdminActual):
    categorias.eliminar(session, categoria_id)
    auditoria.registrar(session, "categoria_eliminada", admin.correo, f"Categoría {categoria_id}")
