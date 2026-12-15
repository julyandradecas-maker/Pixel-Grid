const sesion = exigirSesion();
const NOMBRE_ROL = { usuario: "Usuario", administrador: "Administrador" };
const NOMBRE_ESTADO = { activo: "Cuenta activa", suspendido: "Cuenta suspendida" };

const rejillaImagenes = document.getElementById("mis-imagenes");
const avisoPerfil = document.getElementById("aviso-perfil");

function mostrarUsuario(usuario) {
    document.title = usuario.nombre + " | PixelGrid";
    document.getElementById("perfil-avatar").textContent = iniciales(usuario.nombre);
    document.getElementById("perfil-nombre").textContent = usuario.nombre;
    document.getElementById("perfil-correo").textContent = usuario.correo;
    document.getElementById("perfil-rol").textContent = NOMBRE_ROL[usuario.rol];
    document.getElementById("perfil-estado").textContent = NOMBRE_ESTADO[usuario.estado];
    document.getElementById("dato-miembro").textContent = formatearFecha(usuario.fecha_registro);
}

function mostrarImagenes(imagenes) {
    const categorias = new Set(imagenes.map((imagen) => imagen.categoria.id));
    document.getElementById("dato-imagenes").textContent = imagenes.length;
    document.getElementById("dato-categorias").textContent = categorias.size;
    document.getElementById("dato-ultima").textContent =
        imagenes.length > 0 ? formatearFecha(imagenes[0].fecha_registro) : "Sin publicaciones";

    rejillaImagenes.replaceChildren(...imagenes.map((imagen) => crearTarjeta(
        imagen, imagen.categoria.nombre + " · " + formatearFecha(imagen.fecha_registro))));
    if (imagenes.length === 0) {
        avisoPerfil.textContent = "Todavía no has publicado imágenes. Sube la primera con «Subir imagen».";
    }
    avisoPerfil.hidden = imagenes.length > 0;
}

function mostrarGuardadas(imagenes) {
    document.getElementById("guardadas").replaceChildren(
        ...imagenes.map((imagen) => crearTarjeta(imagen, imagen.usuario.nombre)));
    document.getElementById("aviso-guardadas").hidden = imagenes.length > 0;
}

async function cargarPerfil() {
    try {
        const [usuario, imagenes, guardadas] = await Promise.all([
            pedir("/usuarios/" + sesion.id),
            pedir("/imagenes?usuario_id=" + sesion.id),
            pedir("/imagenes/guardadas"),
        ]);
        mostrarUsuario(usuario);
        mostrarImagenes(imagenes);
        mostrarGuardadas(guardadas);
    } catch (error) {
        if (error.estado === 404) {
            cerrarSesion();
            return;
        }
        avisoPerfil.textContent = error.message;
        avisoPerfil.hidden = false;
    }
}

const formularioClave = document.getElementById("formulario-clave");
const mensajeClave = document.getElementById("mensaje-clave");

function mostrarMensajeClave(texto, esError) {
    mensajeClave.textContent = texto;
    mensajeClave.classList.toggle("cambio-clave__mensaje--error", esError);
    mensajeClave.hidden = false;
}

formularioClave.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const boton = formularioClave.querySelector("button");
    boton.disabled = true;
    try {
        await enviarJSON("/usuarios/" + sesion.id, {
            contrasena_actual: document.getElementById("clave-actual").value,
            contrasena: document.getElementById("clave-nueva").value,
        }, "PUT");
        formularioClave.reset();
        mostrarMensajeClave("Contraseña actualizada.", false);
    } catch (error) {
        mostrarMensajeClave(error.message, true);
    } finally {
        boton.disabled = false;
    }
});

if (sesion !== null) {
    document.getElementById("cerrar-sesion").addEventListener("click", cerrarSesion);
    cargarPerfil();
}
