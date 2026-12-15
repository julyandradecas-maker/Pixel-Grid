const sesion = exigirSesion();
const PAGINA_GALERIA = "galeria_principal.html";
const SECCIONES = ["resumen", "usuarios", "imagenes", "moderacion", "alertas"];
const MOTIVOS = {
    inapropiado: "Contenido inapropiado",
    spam: "Spam o publicidad",
    derechos: "Infringe derechos de autor",
    violencia: "Violencia u odio",
    otro: "Otro motivo",
};
const EVENTOS = {
    login: "Inicio de sesión",
    logout: "Cierre de sesión",
    registro: "Registro",
    login_fallido: "Inicio de sesión fallido",
    cuenta_bloqueada: "Cuenta bloqueada",
    ataque_desde_ip: "Ataque desde una IP",
    acceso_denegado: "Acceso denegado",
    cambio_rol: "Cambio de rol",
    cambio_estado: "Cambio de estado",
    edicion_usuario: "Edición de usuario",
    usuario_eliminado: "Usuario eliminado",
    imagen_eliminada: "Imagen eliminada",
    reportes_descartados: "Reporte descartado",
    categoria_creada: "Categoría creada",
    categoria_editada: "Categoría editada",
    categoria_eliminada: "Categoría eliminada",
};

let usuarios = [];
let imagenes = [];
let reportes = [];
let alertas = [];

function crear(etiqueta, clase, texto) {
    const elemento = document.createElement(etiqueta);
    if (clase) {
        elemento.className = clase;
    }
    if (texto !== undefined) {
        elemento.textContent = texto;
    }
    return elemento;
}

function celda(...hijos) {
    const td = document.createElement("td");
    td.append(...hijos);
    return td;
}

function filaVacia(cuerpo, columnas, texto) {
    const td = crear("td", "tabla__vacia", texto);
    td.colSpan = columnas;
    const fila = document.createElement("tr");
    fila.append(td);
    cuerpo.replaceChildren(fila);
}

function boton(texto, clase, accion) {
    const elemento = crear("button", "boton_tabla " + clase, texto);
    elemento.type = "button";
    elemento.addEventListener("click", accion);
    return elemento;
}

function selector(opciones, valor, accion) {
    const elemento = crear("select", "selector_tabla");
    for (const [clave, texto] of Object.entries(opciones)) {
        elemento.add(new Option(texto, clave, false, clave === valor));
    }
    elemento.addEventListener("change", () => accion(elemento.value));
    return elemento;
}

function fechaUTC(texto) {
    return new Date(/(Z|[+-]\d\d:\d\d)$/.test(texto) ? texto : texto + "Z");
}

function fechaHora(texto) {
    return fechaUTC(texto).toLocaleString("es", { dateStyle: "short", timeStyle: "medium" });
}

function avisar(error) {
    alert(error.message);
}

function mostrarContador(id, cantidad) {
    const contador = document.getElementById(id);
    contador.textContent = cantidad;
    contador.hidden = cantidad === 0;
}

function mostrarSeccion() {
    const actual = SECCIONES.includes(location.hash.slice(1)) ? location.hash.slice(1) : "resumen";
    for (const id of SECCIONES) {
        document.getElementById(id).hidden = id !== actual;
    }
    for (const enlace of document.querySelectorAll(".menu a[href^='#']")) {
        if (enlace.hash === "#" + actual) {
            enlace.setAttribute("aria-current", "page");
        } else {
            enlace.removeAttribute("aria-current");
        }
    }
}

function mostrarResumen() {
    const hace24h = Date.now() - 24 * 60 * 60 * 1000;
    const recientes = alertas.filter((evento) => fechaUTC(evento.fecha).getTime() >= hace24h).length;
    document.getElementById("resumen-usuarios").textContent = usuarios.length;
    document.getElementById("resumen-imagenes").textContent = imagenes.length;
    document.getElementById("resumen-reportes").textContent = agruparReportes().length;
    document.getElementById("resumen-alertas").textContent = recientes;
    mostrarContador("contador-alertas", recientes);
}

function filaUsuario(usuario) {
    const yo = usuario.id === sesion.id;
    const avatar = crear("span", "avatar avatar--chico", iniciales(usuario.nombre));
    const datos = crear("div", "usuario__datos");
    datos.append(crear("p", "usuario__nombre", usuario.nombre + (yo ? " (tú)" : "")), crear("p", "usuario__correo", usuario.correo));
    const quien = crear("div", "usuario");
    quien.append(avatar, datos);

    const rol = selector({ usuario: "Usuario", administrador: "Administrador" }, usuario.rol,
        (valor) => guardarUsuario(usuario.id, { rol: valor }));
    const estado = selector({ activo: "Activo", suspendido: "Suspendido" }, usuario.estado,
        (valor) => guardarUsuario(usuario.id, { estado: valor }));
    rol.setAttribute("aria-label", "Rol de " + usuario.nombre);
    estado.setAttribute("aria-label", "Estado de " + usuario.nombre);
    estado.classList.add("selector_tabla--" + usuario.estado);
    rol.disabled = yo;
    estado.disabled = yo;
    if (yo) {
        rol.title = estado.title = "No puedes cambiar tu propio rol o estado";
    }

    const acciones = crear("div", "acciones");
    acciones.append(boton("Editar", "", () => abrirDialogo(usuario)));
    if (!yo) {
        acciones.append(boton("Eliminar", "boton_tabla--borrar", () => eliminarUsuario(usuario)));
    }

    const fila = document.createElement("tr");
    fila.append(celda(quien), celda(rol), celda(estado), celda(formatearFecha(usuario.fecha_registro)), celda(acciones));
    return fila;
}

function mostrarUsuarios() {
    const texto = document.getElementById("buscar-usuario").value.trim().toLowerCase();
    const rol = document.getElementById("filtro-rol").value;
    const estado = document.getElementById("filtro-estado").value;
    const visibles = usuarios.filter((usuario) =>
        (usuario.nombre.toLowerCase().includes(texto) || usuario.correo.includes(texto))
        && (!rol || usuario.rol === rol) && (!estado || usuario.estado === estado));

    document.getElementById("total-usuarios").textContent = usuarios.length;
    document.getElementById("total-activos").textContent = usuarios.filter((u) => u.estado === "activo").length;
    document.getElementById("total-suspendidos").textContent = usuarios.filter((u) => u.estado === "suspendido").length;

    const cuerpo = document.getElementById("filas-usuarios");
    if (visibles.length === 0) {
        filaVacia(cuerpo, 5, usuarios.length === 0 ? "Todavía no hay usuarios." : "Ningún usuario coincide con la búsqueda.");
    } else {
        cuerpo.replaceChildren(...visibles.map(filaUsuario));
    }
}

async function cargarUsuarios() {
    usuarios = await pedir("/usuarios");
    mostrarUsuarios();
    mostrarResumen();
}

async function guardarUsuario(id, cambios) {
    try {
        await enviarJSON("/usuarios/" + id, cambios, "PUT");
    } catch (error) {
        avisar(error);
    }
    await Promise.all([cargarUsuarios(), cargarAlertas()]).catch(avisar);
}

async function eliminarUsuario(usuario) {
    if (!confirm("¿Eliminar la cuenta de " + usuario.nombre + "? No se puede deshacer.")) {
        return;
    }
    try {
        await pedir("/usuarios/" + usuario.id, { method: "DELETE" });
    } catch (error) {
        avisar(error);
    }
    await Promise.all([cargarUsuarios(), cargarAlertas()]).catch(avisar);
}

const dialogo = document.getElementById("dialogo-usuario");
const formUsuario = document.getElementById("form-usuario");
const errorUsuario = document.getElementById("error-usuario");
let editando = null;

function abrirDialogo(usuario) {
    editando = usuario;
    formUsuario.reset();
    errorUsuario.hidden = true;
    document.getElementById("dialogo-titulo").textContent = usuario ? "Editar usuario" : "Nuevo usuario";
    document.getElementById("campo-contrasena").hidden = usuario !== null;
    document.getElementById("campo-rol").hidden = usuario !== null;
    formUsuario.contrasena.required = usuario === null;
    if (usuario) {
        formUsuario.nombre.value = usuario.nombre;
        formUsuario.correo.value = usuario.correo;
    }
    dialogo.showModal();
}

formUsuario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    const datos = { nombre: formUsuario.nombre.value, correo: formUsuario.correo.value };
    try {
        if (editando) {
            await enviarJSON("/usuarios/" + editando.id, datos, "PUT");
        } else {
            const nuevo = await enviarJSON("/usuarios", { ...datos, contrasena: formUsuario.contrasena.value });
            if (formUsuario.rol.value === "administrador") {
                await enviarJSON("/usuarios/" + nuevo.id, { rol: "administrador" }, "PUT");
            }
        }
        dialogo.close();
        await Promise.all([cargarUsuarios(), cargarAlertas()]);
    } catch (error) {
        errorUsuario.textContent = error.message;
        errorUsuario.hidden = false;
    }
});

document.getElementById("cancelar-usuario").addEventListener("click", () => dialogo.close());
document.getElementById("nuevo-usuario").addEventListener("click", () => abrirDialogo(null));
for (const id of ["buscar-usuario", "filtro-rol", "filtro-estado"]) {
    document.getElementById(id).addEventListener("input", mostrarUsuarios);
}

function miniatura(imagen) {
    const foto = crear("img", "miniatura");
    foto.src = imagen.url;
    foto.alt = "";
    foto.loading = "lazy";
    const enlace = crear("a", "imagen_enlace");
    enlace.href = "des_img.html?id=" + imagen.id;
    enlace.append(foto, crear("span", "", imagen.titulo));
    return enlace;
}

async function eliminarImagen(imagen) {
    if (!confirm("¿Eliminar «" + imagen.titulo + "» de " + imagen.usuario.nombre + "? No se puede deshacer.")) {
        return;
    }
    try {
        await pedir("/imagenes/" + imagen.id, { method: "DELETE" });
    } catch (error) {
        avisar(error);
    }
    await Promise.all([cargarImagenes(), cargarReportes(), cargarAlertas()]).catch(avisar);
}

function mostrarImagenes() {
    const cuerpo = document.getElementById("filas-imagenes");
    if (imagenes.length === 0) {
        filaVacia(cuerpo, 5, "Todavía no hay imágenes.");
        return;
    }
    cuerpo.replaceChildren(...imagenes.map((imagen) => {
        const fila = document.createElement("tr");
        fila.append(celda(miniatura(imagen)), celda(imagen.usuario.nombre), celda(imagen.categoria.nombre),
            celda(formatearFecha(imagen.fecha_registro)),
            celda(boton("Eliminar", "boton_tabla--borrar", () => eliminarImagen(imagen))));
        return fila;
    }));
}

async function cargarImagenes() {
    imagenes = await pedir("/imagenes");
    mostrarImagenes();
    mostrarResumen();
}

function agruparReportes() {
    const grupos = new Map();
    for (const reporte of reportes) {
        if (!grupos.has(reporte.imagen.id)) {
            grupos.set(reporte.imagen.id, { imagen: reporte.imagen, reportes: [] });
        }
        grupos.get(reporte.imagen.id).reportes.push(reporte);
    }
    return [...grupos.values()];
}

async function dejarPasar(imagen) {
    try {
        await pedir("/imagenes/" + imagen.id + "/reportes", { method: "DELETE" });
    } catch (error) {
        avisar(error);
    }
    await Promise.all([cargarReportes(), cargarAlertas()]).catch(avisar);
}

function tarjetaReporte(grupo) {
    const { imagen } = grupo;
    const cantidad = grupo.reportes.length;
    const cabecera = crear("div", "reporte__cabecera");
    const datos = crear("div");
    datos.append(crear("h2", "reporte__titulo", imagen.titulo),
        crear("p", "reporte__autor", "Publicada por " + imagen.usuario.nombre),
        crear("p", "reporte__cantidad", cantidad + (cantidad === 1 ? " reporte" : " reportes")));
    const foto = miniatura(imagen);
    foto.querySelector("span").remove();
    foto.classList.add("reporte__foto");
    cabecera.append(foto, datos);

    const motivos = crear("ul", "reporte__motivos");
    for (const reporte of grupo.reportes) {
        const item = crear("li");
        item.append(crear("strong", "", MOTIVOS[reporte.motivo] || reporte.motivo),
            crear("span", "", " · " + reporte.usuario.nombre + " · " + fechaHora(reporte.fecha)));
        if (reporte.detalle) {
            item.append(crear("p", "reporte__detalle", reporte.detalle));
        }
        motivos.append(item);
    }

    const acciones = crear("div", "reporte__acciones");
    acciones.append(boton("Dejar pasar", "", () => dejarPasar(imagen)),
        boton("Eliminar imagen", "boton_tabla--borrar", () => eliminarImagen(imagen)));

    const tarjeta = crear("article", "reporte");
    tarjeta.append(cabecera, motivos, acciones);
    return tarjeta;
}

async function cargarReportes() {
    reportes = await pedir("/imagenes/reportes");
    const grupos = agruparReportes();
    document.getElementById("lista-reportes").replaceChildren(...grupos.map(tarjetaReporte));
    document.getElementById("sin-reportes").hidden = grupos.length > 0;
    mostrarContador("contador-moderacion", grupos.length);
    mostrarResumen();
}

async function cargarAlertas() {
    alertas = await pedir("/auditoria?solo_alertas=true");
    const eventos = document.getElementById("filtro-eventos").value === "todos" ? await pedir("/auditoria") : alertas;
    const cuerpo = document.getElementById("filas-eventos");
    if (eventos.length === 0) {
        filaVacia(cuerpo, 6, "No hay eventos registrados.");
    } else {
        cuerpo.replaceChildren(...eventos.map((evento) => {
            const nivel = crear("span", "nivel nivel--" + evento.nivel, evento.nivel === "alerta" ? "Alerta" : "Info");
            const fila = document.createElement("tr");
            fila.append(celda(fechaHora(evento.fecha)), celda(nivel), celda(EVENTOS[evento.tipo] || evento.tipo),
                celda(evento.actor || "—"), celda(evento.ip || "—"), celda(evento.detalle || "—"));
            return fila;
        }));
    }
    mostrarResumen();
}

document.getElementById("filtro-eventos").addEventListener("change", () => cargarAlertas().catch(avisar));

async function iniciar() {
    document.getElementById("admin-nombre").textContent = sesion.nombre;
    document.getElementById("admin-avatar").textContent = iniciales(sesion.nombre);
    document.getElementById("cerrar-sesion").addEventListener("click", cerrarSesion);
    window.addEventListener("hashchange", mostrarSeccion);
    mostrarSeccion();
    try {
        await cargarUsuarios();
    } catch (error) {
        if (error.estado === 403) {
            location.replace(PAGINA_GALERIA);
            return;
        }
        const aviso = document.getElementById("aviso-admin");
        aviso.textContent = error.message;
        aviso.hidden = false;
        return;
    }
    await Promise.all([cargarImagenes(), cargarReportes(), cargarAlertas()]).catch(avisar);
}

if (sesion !== null && sesion.rol !== "administrador") {
    location.replace(PAGINA_GALERIA);
} else if (sesion !== null) {
    iniciar();
}
