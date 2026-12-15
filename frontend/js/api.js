const API_URL = ["localhost", "127.0.0.1"].includes(location.hostname) ? "https://localhost:8000/api" : "/api";

function pedir(ruta, ajustes = {}) {
    const sesion = obtenerSesion();
    return new Promise((resolver, rechazar) => {
        $.ajax({ url: API_URL + ruta, timeout: 20000, xhrFields: { withCredentials: true }, ...ajustes })
            .done((datos) => resolver(datos))
            .fail((xhr, estado) => {
                if (xhr.status === 401 && sesion !== null) {
                    borrarSesion();
                    location.replace(PAGINA_LOGIN);
                }
                const error = new Error(xhr.status === 0 ? errorDeConexion(estado) : mensajeDeError(leerJSON(xhr)));
                error.estado = xhr.status;
                rechazar(error);
            });
    });
}

function enviarJSON(ruta, objeto, metodo = "POST") {
    return pedir(ruta, { method: metodo, contentType: "application/json", data: JSON.stringify(objeto) });
}

function enviarFormulario(ruta, formData) {
    return pedir(ruta, { method: "POST", data: formData, processData: false, contentType: false });
}

function errorDeConexion(estado) {
    return estado === "timeout"
        ? "El servidor tardó demasiado en responder. Inténtalo de nuevo."
        : "No se pudo conectar con el servidor. Revisa tu conexión a Internet.";
}

function leerJSON(xhr) {
    try {
        return xhr.responseJSON ?? JSON.parse(xhr.responseText);
    } catch {
        return null;
    }
}

function mensajeDeError(datos) {
    if (datos && typeof datos.detail === "string") {
        return datos.detail;
    }
    if (datos && Array.isArray(datos.detail)) {
        const propio = datos.detail.find((error) => error.type === "value_error");
        if (propio) {
            return propio.msg.replace("Value error, ", "");
        }
        const campos = datos.detail.map((error) => error.loc[error.loc.length - 1]);
        return "Revisa estos datos: " + campos.join(", ");
    }
    return "Ocurrió un error inesperado.";
}

function formatearFecha(textoFecha) {
    return new Date(textoFecha).toLocaleDateString("es", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    });
}

function iniciales(nombre) {
    return nombre
        .split(" ")
        .filter((palabra) => palabra !== "")
        .slice(0, 2)
        .map((palabra) => palabra[0].toUpperCase())
        .join("");
}

function crearTarjeta(imagen, textoDetalle) {
    const foto = document.createElement("img");
    foto.src = imagen.url;
    foto.alt = imagen.titulo;
    foto.loading = "lazy";

    const enlace = document.createElement("a");
    enlace.className = "tarjeta__enlace";
    enlace.href = "des_img.html?id=" + imagen.id;
    enlace.append(foto);

    const titulo = document.createElement("h3");
    titulo.className = "tarjeta__titulo";
    titulo.textContent = imagen.titulo;

    const detalle = document.createElement("p");
    detalle.className = "tarjeta__autor";
    detalle.textContent = textoDetalle;

    const tarjeta = document.createElement("article");
    tarjeta.className = "tarjeta";
    tarjeta.append(enlace, titulo, detalle);
    return tarjeta;
}
