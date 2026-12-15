const PAGINA_GALERIA = "galeria_principal.html";
const formularioLogin = document.getElementById("formulario-login");
const mensajeLogin = document.getElementById("mensaje-login");
const botonIngresar = formularioLogin.querySelector(".datos__enviar");

function mostrarMensajeLogin(texto, esError) {
    mensajeLogin.textContent = texto;
    mensajeLogin.classList.toggle("datos__aviso--error", esError);
    mensajeLogin.hidden = false;
}

if (obtenerSesion() !== null) {
    location.replace(PAGINA_GALERIA);
}

if (new URLSearchParams(location.search).has("registrado")) {
    mostrarMensajeLogin("Cuenta creada. Ya puedes iniciar sesión.", false);
}

formularioLogin.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    botonIngresar.disabled = true;

    try {
        const recordar = document.getElementById("terminos").checked;
        const usuario = await enviarJSON("/usuarios/login", {
            correo: document.getElementById("usuario").value,
            contrasena: document.getElementById("contraseña").value,
            recordar,
        });
        guardarSesion(usuario, recordar);
        location.href = PAGINA_GALERIA;
    } catch (error) {
        mostrarMensajeLogin(error.message, true);
        botonIngresar.disabled = false;
    }
});
