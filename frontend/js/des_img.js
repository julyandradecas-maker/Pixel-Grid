const sesion = exigirSesion();
const $detalle = $("#detalle");
const $aviso = $("#aviso-detalle");
const $similares = $("#similares");
const $botonMeGusta = $("#me-gusta");
const $botonGuardar = $("#guardar");

function mostrarAviso(texto, tipo = "") {
    $aviso.removeClass("aviso--cargando aviso--error").addClass(tipo).text(texto).prop("hidden", false);
}

function mostrarError(error) {
    $detalle.prop("hidden", true);
    $similares.prop("hidden", true);
    mostrarAviso(error.message.endsWith(".") ? error.message + " " : error.message + ". ", "aviso--error");
    if (error.estado === 0) {
        $aviso.append($("<button>", { type: "button", class: "aviso__boton", text: "Reintentar" }).on("click", iniciar), " ");
    }
    $aviso.append($("<a>", { href: "galeria_principal.html", text: "Volver a la galería" }));
}

function mostrarImagen(imagen) {
    const $foto = $("#imagen-principal");
    $foto.one("load", () => $("#ficha-resolucion").text($foto[0].naturalWidth + " x " + $foto[0].naturalHeight))
        .attr({ src: imagen.url, alt: imagen.titulo });

    document.title = imagen.titulo + " | PixelGrid";
    $("#imagen-categoria").text(imagen.categoria.nombre);
    $("#imagen-titulo").text(imagen.titulo);
    $("#imagen-descripcion").text(imagen.descripcion || "Esta imagen no tiene descripción.");
    $("#autor-avatar").text(iniciales(imagen.usuario.nombre));
    $("#autor-nombre").text(imagen.usuario.nombre);
    $("#ficha-fecha").text(formatearFecha(imagen.fecha_registro));
    $("#propietario").prop("hidden", imagen.usuario.id !== sesion.id);

    $aviso.prop("hidden", true);
    $detalle.prop("hidden", false);
}

function mostrarReacciones(estado) {
    $botonMeGusta.attr("aria-pressed", estado.mi_me_gusta);
    $botonGuardar.attr("aria-pressed", estado.guardada);
    $("#texto-me-gusta").text(estado.me_gusta > 0 ? "Me gusta · " + estado.me_gusta : "Me gusta");
    $("#texto-guardar").text(
        $botonGuardar.prop("disabled") ? "No permitido" : estado.guardada ? "Guardada" : "Guardar");
}

function alternar($boton, ruta) {
    if ($boton.attr("aria-busy") === "true") {
        return;
    }
    const activa = $boton.attr("aria-pressed") === "true";
    $boton.attr("aria-busy", "true");
    pedir(ruta, { method: activa ? "DELETE" : "PUT" })
        .then(mostrarReacciones)
        .catch((error) => alert(error.message))
        .finally(() => $boton.removeAttr("aria-busy"));
}

function compartir() {
    const $texto = $("#texto-compartir");
    navigator.clipboard.writeText(location.href)
        .then(() => {
            $texto.text("Enlace copiado");
            setTimeout(() => $texto.text("Compartir"), 2000);
        })
        // El portapapeles solo existe en HTTPS o localhost.
        .catch(() => prompt("Copia el enlace de la imagen:", location.href));
}

function eliminar(ruta) {
    if (!confirm("¿Eliminar esta imagen? No se puede deshacer.")) {
        return;
    }
    pedir(ruta, { method: "DELETE" })
        .then(() => (location.href = "perfil.html"))
        .catch((error) => alert(error.message));
}

function prepararAcciones(imagen) {
    const ruta = "/imagenes/" + imagen.id;
    if (!imagen.permite_guardar && imagen.usuario.id !== sesion.id) {
        $botonGuardar.prop("disabled", true).attr("title", "El autor no permite guardar esta imagen");
    }
    $botonMeGusta.off("click").on("click", () => alternar($botonMeGusta, ruta + "/reacciones/me_gusta"));
    $botonGuardar.off("click").on("click", () => alternar($botonGuardar, ruta + "/reacciones/guardada"));
    $("#compartir").off("click").on("click", compartir);
    $("#editar").attr("href", "subir_img.html?editar=" + imagen.id);
    $("#eliminar").off("click").on("click", () => eliminar(ruta));
    pedir(ruta + "/reacciones").then(mostrarReacciones).catch(() => {});
}

function prepararReporte(imagen) {
    const dialogo = $("#dialogo-reporte")[0];
    const $formulario = $("#form-reporte");
    const $error = $("#error-reporte");
    const $botonReportar = $("#reportar");

    $("#bloque-reportar").prop("hidden", imagen.usuario.id === sesion.id);
    $botonReportar.off("click").on("click", () => {
        $formulario[0].reset();
        $error.prop("hidden", true);
        dialogo.showModal();
    });
    $("#cancelar-reporte").off("click").on("click", () => dialogo.close());
    $formulario.off("submit").on("submit", (evento) => {
        evento.preventDefault();
        enviarJSON("/imagenes/" + imagen.id + "/reportes", {
            motivo: $formulario.find("[name=motivo]").val(),
            detalle: $formulario.find("[name=detalle]").val(),
        })
            .then(() => {
                dialogo.close();
                $botonReportar.prop("disabled", true);
                $("#texto-reportar").text("Gracias. Un administrador revisará la imagen.");
            })
            .catch((fallo) => $error.text(fallo.message).prop("hidden", false));
    });
}

function cargarSimilares(imagen) {
    return pedir("/imagenes?categoria_id=" + imagen.categoria.id).then((deLaCategoria) => {
        const otras = deLaCategoria.filter((otra) => otra.id !== imagen.id).slice(0, 4);
        $("#similares-grid").empty().append(otras.map((otra) => crearTarjeta(otra, otra.usuario.nombre)));
        $similares.prop("hidden", otras.length === 0);
    });
}

function iniciar() {
    const id = new URLSearchParams(location.search).get("id");
    if (id === null || !/^\d+$/.test(id)) {
        mostrarError(new Error("No se indicó qué imagen mostrar."));
        return;
    }

    mostrarAviso("Cargando imagen...", "aviso--cargando");
    pedir("/imagenes/" + id)
        .then((imagen) => {
            mostrarImagen(imagen);
            prepararAcciones(imagen);
            prepararReporte(imagen);
            cargarSimilares(imagen).catch(() => {});
        })
        .catch(mostrarError);
}

if (sesion !== null) {
    iniciar();
}
