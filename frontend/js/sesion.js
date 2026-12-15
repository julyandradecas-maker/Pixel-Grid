const CLAVE_SESION = "pixelgrid_sesion";
const PAGINA_LOGIN = "login.html";

function obtenerSesion() {
    const guardada = localStorage.getItem(CLAVE_SESION) || sessionStorage.getItem(CLAVE_SESION);
    if (!guardada) {
        return null;
    }
    try {
        const sesion = JSON.parse(guardada);
        return sesion.id ? sesion : null;
    } catch {
        return null;
    }
}

function guardarSesion(usuario, recordar) {
    borrarSesion();
    const almacen = recordar ? localStorage : sessionStorage;
    almacen.setItem(CLAVE_SESION, JSON.stringify({
        id: usuario.id,
        nombre: usuario.nombre,
        correo: usuario.correo,
        rol: usuario.rol,
    }));
}

function borrarSesion() {
    localStorage.removeItem(CLAVE_SESION);
    sessionStorage.removeItem(CLAVE_SESION);
}

async function cerrarSesion() {
    await pedir("/usuarios/logout", { method: "POST" }).catch(() => {});
    borrarSesion();
    location.href = PAGINA_LOGIN;
}

function mostrarEnlacesAdmin(rol) {
    for (const elemento of document.querySelectorAll("[data-solo-admin]")) {
        elemento.hidden = rol !== "administrador";
    }
}

function exigirSesion() {
    const sesion = obtenerSesion();
    if (sesion === null) {
        location.replace(PAGINA_LOGIN);
        return null;
    }

    mostrarEnlacesAdmin(sesion.rol);
    pedir("/usuarios/" + sesion.id).then((usuario) => {
        if (obtenerSesion() !== null) {
            guardarSesion(usuario, localStorage.getItem(CLAVE_SESION) !== null);
            mostrarEnlacesAdmin(usuario.rol);
        }
    }).catch(() => {});

    const avatar = document.querySelector(".avatar_diseño");
    if (avatar) {
        avatar.textContent = iniciales(sesion.nombre);
        avatar.title = sesion.nombre;
    }
    return sesion;
}
