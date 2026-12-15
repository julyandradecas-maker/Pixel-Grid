const sesion = exigirSesion();

const $categorias = $("#lista-categorias");
const $galeria = $("#galeria");
const $aviso = $("#aviso-galeria");
const $avisoNueva = $("#aviso-nueva");
const $buscadores = $(".buscador__campo");
const $botonFiltros = $("#boton-filtros");
const $panelFiltros = $("#panel-filtros");
const $orden = $("#filtro-orden");
const $mias = $("#filtro-mias");
const $cantidadFiltros = $("#cantidad-filtros");
const nuevaId = Number(new URLSearchParams(location.search).get("nueva"));

let imagenes = [];
let categoriaActual = null;
let ultimaPeticion = 0;

function crearPastilla(nombre, categoriaId) {
    const $enlace = $("<a>", { href: "#", class: "cat_link", text: nombre }).data("categoria", categoriaId);
    return $("<li>").append($enlace);
}

function crearFoto(imagen) {
    return $("<article>", { class: "foto" }).toggleClass("foto--nueva", imagen.id === nuevaId).append(
        $("<a>", { class: "foto__enlace", href: "des_img.html?id=" + imagen.id }).append(
            $("<img>", { src: imagen.url, alt: imagen.titulo, loading: "lazy" }),
            $("<div>", { class: "foto__info" }).append(
                $("<span>", { class: "foto__categoria", text: imagen.categoria.nombre }),
                $("<h3>", { class: "foto__titulo", text: imagen.titulo }),
                $("<p>", { class: "foto__descripcion", text: imagen.descripcion || "Sin descripción." }),
                $("<p>", { class: "foto__autor", text: "por " + imagen.usuario.nombre }),
            ),
        ),
    );
}

function mostrarAviso(texto, tipo = "") {
    $aviso.removeClass("aviso--cargando aviso--error").addClass(tipo).text(texto).prop("hidden", false);
}

function mostrarImagenes() {
    const texto = $buscadores.first().val().trim().toLowerCase();
    const visibles = imagenes.filter((imagen) =>
        (!$mias.prop("checked") || imagen.usuario.id === sesion.id)
        && [imagen.titulo, imagen.categoria.nombre, imagen.usuario.nombre, imagen.descripcion || ""]
            .some((campo) => campo.toLowerCase().includes(texto)));
    if ($orden.val() === "antiguas") {
        visibles.reverse();
    } else if ($orden.val() === "titulo") {
        visibles.sort((a, b) => a.titulo.localeCompare(b.titulo, "es"));
    }

    const activos = ($orden.val() !== "recientes") + $mias.prop("checked");
    $cantidadFiltros.text(activos).prop("hidden", activos === 0);

    $galeria.empty().append(visibles.map(crearFoto));
    if (visibles.length > 0) {
        $aviso.prop("hidden", true);
    } else if (imagenes.length === 0) {
        mostrarAviso(categoriaActual === null
            ? "Todavía no hay imágenes. Sube la primera con el botón «Subir»."
            : "No hay imágenes en esta categoría.");
    } else {
        mostrarAviso("Ninguna imagen coincide con la búsqueda o los filtros.");
    }
}

function mostrarNueva() {
    const imagen = imagenes.find((otra) => otra.id === nuevaId);
    if (imagen) {
        $avisoNueva.text("«" + imagen.titulo + "» se registró y ya aparece en la galería.").prop("hidden", false);
        $galeria.find(".foto--nueva")[0]?.scrollIntoView({ block: "center" });
    }
    history.replaceState(null, "", location.pathname);
}

function firma(lista) {
    return JSON.stringify(lista.map((imagen) => [imagen.id, imagen.titulo, imagen.descripcion, imagen.categoria.id]));
}

function cargarImagenes(categoriaId, silencioso = false) {
    const peticion = ++ultimaPeticion;
    categoriaActual = categoriaId;
    if (!silencioso) {
        $galeria.empty();
        mostrarAviso("Cargando imágenes...", "aviso--cargando");
    }
    $galeria.attr("aria-busy", "true");

    const ruta = categoriaId === null ? "/imagenes" : "/imagenes?categoria_id=" + categoriaId;
    return pedir(ruta)
        .then((datos) => {
            if (peticion !== ultimaPeticion || (silencioso && firma(datos) === firma(imagenes))) {
                return;
            }
            imagenes = datos;
            mostrarImagenes();
        })
        .catch((error) => {
            if (peticion !== ultimaPeticion || silencioso) {
                return;
            }
            imagenes = [];
            $galeria.empty();
            mostrarAviso(error.message, "aviso--error");
            $aviso.append(" ", $("<button>", { type: "button", class: "aviso__boton", text: "Reintentar" })
                .on("click", reintentar));
        })
        .finally(() => $galeria.removeAttr("aria-busy"));
}

function cargarCategorias() {
    return pedir("/categorias").then((categorias) => {
        const $todas = crearPastilla("Todo", null);
        $todas.find(".cat_link").addClass("cat_link--activo");
        $categorias.empty().append($todas, categorias.map((categoria) => crearPastilla(categoria.nombre, categoria.id)));
    });
}

function reintentar() {
    if ($categorias.find(".cat_link").length === 1) {
        cargarCategorias().catch(() => {});
    }
    cargarImagenes(categoriaActual);
}

function abrirFiltros(abrir) {
    $panelFiltros.prop("hidden", !abrir);
    $botonFiltros.attr("aria-expanded", abrir);
}

$categorias.on("click", ".cat_link", function (evento) {
    evento.preventDefault();
    $categorias.find(".cat_link").removeClass("cat_link--activo");
    $(this).addClass("cat_link--activo");
    cargarImagenes($(this).data("categoria") ?? null);
});
$buscadores.on("input", function () {
    $buscadores.val($(this).val());
    mostrarImagenes();
});
$botonFiltros.on("click", () => abrirFiltros($panelFiltros.prop("hidden")));
$(document).on("keydown", (evento) => {
    if (evento.key === "Escape") {
        abrirFiltros(false);
    }
});
$orden.add($mias).on("change", mostrarImagenes);
$("#limpiar-filtros").on("click", () => {
    $orden.val("recientes");
    $mias.prop("checked", false);
    mostrarImagenes();
});

$(document).on("visibilitychange", () => {
    if (!document.hidden) {
        cargarImagenes(categoriaActual, true);
    }
});

if (sesion !== null) {
    cargarCategorias().catch(() => {});
    cargarImagenes(null).then(() => {
        if (nuevaId) {
            mostrarNueva();
        }
    });
}
