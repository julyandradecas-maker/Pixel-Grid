from fastapi import HTTPException, status
from sqlmodel import Session, col, func, select
from models import Categoria, Imagen
from schemas import CategoriaActualizar, CategoriaCrear


def listar(session: Session) -> list[Categoria]:
    return list(session.exec(select(Categoria).order_by(col(Categoria.nombre))).all())


def obtener(session: Session, categoria_id: int) -> Categoria:
    categoria = session.get(Categoria, categoria_id)
    if categoria is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"La categoría {categoria_id} no existe")
    return categoria


def _comprobar_nombre_libre(session: Session, nombre: str, excepto_id: int | None = None):
    for categoria in session.exec(select(Categoria)).all():
        if categoria.id != excepto_id and categoria.nombre.casefold() == nombre.casefold():
            raise HTTPException(status.HTTP_409_CONFLICT, "Ya existe una categoría con ese nombre")


def crear(session: Session, datos: CategoriaCrear) -> Categoria:
    _comprobar_nombre_libre(session, datos.nombre)

    categoria = Categoria(nombre=datos.nombre, descripcion=datos.descripcion or None)
    session.add(categoria)
    session.commit()
    session.refresh(categoria)
    return categoria


def actualizar(session: Session, categoria_id: int, datos: CategoriaActualizar) -> Categoria:
    categoria = obtener(session, categoria_id)
    cambios = datos.model_dump(exclude_unset=True)

    if cambios.get("nombre") is None:
        cambios.pop("nombre", None)  # el nombre es obligatorio: no se puede vaciar
    else:
        _comprobar_nombre_libre(session, cambios["nombre"], excepto_id=categoria.id)
    if "descripcion" in cambios:
        cambios["descripcion"] = cambios["descripcion"] or None

    categoria.sqlmodel_update(cambios)
    session.add(categoria)
    session.commit()
    session.refresh(categoria)
    return categoria


def eliminar(session: Session, categoria_id: int) -> None:
    categoria = obtener(session, categoria_id)

    total = session.exec(
        select(func.count()).select_from(Imagen).where(Imagen.categoria_id == categoria.id)
    ).one()
    if total > 0:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"No se puede eliminar: la categoría tiene {total} imagen(es) asociadas. "
            "Muévelas a otra categoría primero.",
        )

    session.delete(categoria)
    session.commit()


CATEGORIAS_INICIALES = [
    ("Naturaleza", "Paisajes, flora y fauna"),
    ("Viajes", "Lugares y recorridos por el mundo"),
    ("Arquitectura", "Edificios, estructuras e interiores"),
    ("Urbano", "La vida en la ciudad"),
    ("Diseño", "Composiciones gráficas y piezas visuales"),
]


def crear_iniciales(session: Session) -> None:
    # Solo actúa con la tabla vacía: si ya hay categorías, no toca nada.
    if session.exec(select(Categoria)).first() is not None:
        return
    for nombre, descripcion in CATEGORIAS_INICIALES:
        session.add(Categoria(nombre=nombre, descripcion=descripcion))
    session.commit()
