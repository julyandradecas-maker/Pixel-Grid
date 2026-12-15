const formularioRegistro = document.getElementById("formulario-registro");
const mensajeRegistro = document.getElementById("mensaje-registro");
const botonRegistro = formularioRegistro.querySelector(".datos__enviar");

formularioRegistro.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    mensajeRegistro.hidden = true;
    botonRegistro.disabled = true;
    const nombre = document.getElementById("nombre").value.trim();
    const apellido = document.getElementById("apellido").value.trim();

    try {
        await enviarJSON("/usuarios", {
            nombre: nombre + " " + apellido,
            correo: document.getElementById("correo").value,
            contrasena: document.getElementById("contraseña").value,
        });
        location.href = "login.html?registrado=1";
    } catch (error) {
        mensajeRegistro.textContent = error.message;
        mensajeRegistro.hidden = false;
        botonRegistro.disabled = false;
    }
});
