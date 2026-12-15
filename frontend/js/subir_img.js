const sesion = exigirSesion();

const $formulario = $("#formulario-imagen");
const $archivo = $("#archivo");
const $zona = $(".nueva_img--borde");
const $titulo = $("#titulo");
const $categoria = $("#tipo");
const $descripcion = $("#mensaje");
const $contador = $(".form_input__contador");
const $mensaje = $("#mensaje-formulario");
const $boton = $formulario.find(".registrar");
const TIPOS_PERMITIDOS = ["image/jpeg", "image/png", "image/webp"];
const TAMANO_MAXIMO = 15 * 1024 * 1024;
const parametroEditar = new URLSearchParams(location.search).get("editar");
const editarId = /^\d+$/.test(parametroEditar) ? parametroEditar : null;

function mostrarMensaje(texto) {
    $mensaje.text(texto).prop("hidden", false);
}

function validar() {
    const errores = [];
    const archivo = $archivo[0].files[0];
    if (!editarId) {
        if (!archivo) {
            errores.push([$zona, "Elige la imagen que quieres subir."]);
        } else if (!TIPOS_PERMITIDOS.includes(archivo.type)) {
            errores.push([$zona, "Solo se aceptan imágenes JPG, PNG o WEBP."]);
        } else if (archivo.size > TAMANO_MAXIMO) {
            errores.push([$zona, "La imagen supera el máximo de 15 MB."]);
        }
    }

    const titulo = $titulo.val().trim();
    if (titulo === "") {
        errores.push([$titulo, "Escribe un título para la imagen."]);
    } else if (titulo.length > 120) {
        errores.push([$titulo, "El título admite como máximo 120 caracteres."]);
    }
    if (!$categoria.val()) {
        errores.push([$categoria, "Elige una categoría."]);
    }
    if ($descripcion.val().trim().length > 500) {
        errores.push([$descripcion, "La descripción admite como máximo 500 caracteres."]);
    }
    return errores;
}

function campoAccesible($campo) {
    return $campo.is($zona) ? $archivo : $campo;
}

function marcarError($campo, texto) {
    const id = "error-" + campoAccesible($campo).attr("id");
    $campo.addClass("campo--error").after($("<p>", { class: "campo__error", id, text: texto }));
    campoAccesible($campo).attr({ "aria-invalid": "true", "aria-describedby": id });
}

function limpiarError($campo) {
    $campo.removeClass("campo--error").next(".campo__error").remove();
    campoAccesible($campo).removeAttr("aria-invalid aria-describedby");
}

function cargarCategorias() {
    return pedir("/categorias").then((categorias) => {
        $categoria.empty().append(
            new Option("Selecciona una categoría", ""),
            categorias.map((categoria) => new Option(categoria.nombre, categoria.id)),
        );
    });
}

function cargarEdicion() {
    return pedir("/imagenes/" + editarId).then((imagen) => {
        if (imagen.usuario.id !== sesion.id) {
            location.replace("des_img.html?id=" + editarId);
            return;
        }
        $(".titulo p").text("Editar publicación");
        $(".titulo h1").text("Edita tu imagen");
        $(".titulo h3").text("Cambia el título, la categoría o la descripción");
        $(".subir_archivo").prop("hidden", true);
        $titulo.val(imagen.titulo);
        $categoria.val(imagen.categoria.id);
        $descripcion.val(imagen.descripcion || "").trigger("input");
        $("#guardar").prop("checked", imagen.permite_guardar);
        $boton.text("Guardar cambios");
    });
}

function mostrarArchivoElegido() {
    const archivo = $archivo[0].files[0];
    limpiarError($zona);
    $(".zona__titulo").text(archivo ? archivo.name : "Arrastra tu imagen aquí");
    $(".zona__enlace").text(archivo ? "Haz clic para elegir otra imagen" : "o haz clic para explorar tus archivos");
}

function guardar() {
    const textoBoton = $boton.text();
    $boton.prop("disabled", true).text("Guardando...");
    $titulo.val($titulo.val().trim());

    const peticion = editarId
        ? enviarJSON("/imagenes/" + editarId, {
            titulo: $titulo.val(),
            categoria_id: Number($categoria.val()),
            descripcion: $descripcion.val(),
            permite_guardar: $("#guardar").prop("checked"),
        }, "PUT")
        : enviarFormulario("/imagenes", new FormData($formulario[0]));

    peticion
        .then((imagen) => {
            location.href = editarId ? "des_img.html?id=" + editarId : "galeria_principal.html?nueva=" + imagen.id;
        })
        .catch((error) => {
            mostrarMensaje(error.message);
            $boton.prop("disabled", false).text(textoBoton);
        });
}

$archivo.on("change", mostrarArchivoElegido);
$zona.on("dragover", (evento) => evento.preventDefault());
$zona.on("drop", (evento) => {
    evento.preventDefault();
    const soltado = evento.originalEvent.dataTransfer.files[0];
    if (soltado) {
        const unSoloArchivo = new DataTransfer();
        unSoloArchivo.items.add(soltado);
        $archivo[0].files = unSoloArchivo.files;
        mostrarArchivoElegido();
    }
});
$descripcion.on("input", () => $contador.text($descripcion.val().length + " / 500 caracteres"));
$titulo.add($categoria).add($descripcion).on("input change", function () {
    limpiarError($(this));
});

$formulario.on("submit", (evento) => {
    evento.preventDefault();
    $mensaje.prop("hidden", true);
    $(".campo--error").each(function () {
        limpiarError($(this));
    });

    const errores = validar();
    if (errores.length > 0) {
        errores.forEach(([$campo, texto]) => marcarError($campo, texto));
        errores[0][0][0].scrollIntoView({ block: "center" });
        campoAccesible(errores[0][0]).trigger("focus");
        return;
    }
    guardar();
});

if (sesion !== null) {
    cargarCategorias()
        .then(() => (editarId ? cargarEdicion() : null))
        .catch((error) => mostrarMensaje("No se pudo cargar el formulario: " + error.message));
}
