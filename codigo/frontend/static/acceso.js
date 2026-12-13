const registro = document.getElementById("form-registro");
const pantallas = ["acceso", "registro", "confirmacion-registro"];
const campos = [...registro.querySelectorAll("input:not([type=hidden])")];
const enviado = document.getElementById("confirmacion-registro").dataset.creado === "si";

function cambiarPantalla(enfocar) {
  let destino = location.hash.slice(1) || (registro.querySelector(".errorlist") ? "registro" : "acceso");
  if (destino === "confirmacion-registro" && !enviado) {
    destino = "registro";
    history.replaceState(null, "", "#registro");
  }
  if (!pantallas.includes(destino)) destino = "acceso";
  for (const id of pantallas) {
    document.getElementById(id).hidden = id !== destino;
  }
  document.title = document.querySelector("#" + destino + " h1").textContent + " · Doma";
  if (enfocar) document.querySelector("#" + destino + " h1").focus();
}

for (const boton of document.querySelectorAll(".ver-clave")) {
  boton.hidden = false;
  boton.addEventListener("click", () => {
    const campo = document.getElementById(boton.getAttribute("aria-controls"));
    const mostrar = campo.type === "password";
    campo.type = mostrar ? "text" : "password";
    boton.setAttribute("aria-pressed", String(mostrar));
  });
}

function mensajeError(campo) {
  if (!campo.value.trim()) return "Completa este campo.";
  if (campo.validity.patternMismatch) return "La cédula debe tener exactamente 10 dígitos.";
  if (campo.validity.typeMismatch) return "Ingresa un correo electrónico válido.";
  if (campo.id === "clave" && campo.value.length < 8) return "La contraseña debe tener al menos 8 caracteres.";
  if (campo.id === "confirmacion" && campo.value !== document.getElementById("clave").value) {
    return "Las contraseñas no coinciden.";
  }
  return "";
}

function validarCampo(campo) {
  const mensaje = mensajeError(campo);
  const aviso = document.getElementById("error-" + campo.id);
  aviso.textContent = mensaje;
  aviso.hidden = !mensaje;
  campo.setAttribute("aria-invalid", String(Boolean(mensaje)));
  return !mensaje;
}

registro.addEventListener("input", ({ target }) => {
  if (target.hasAttribute("aria-invalid")) validarCampo(target);
  const confirmacion = document.getElementById("confirmacion");
  if (target.id === "clave" && confirmacion.hasAttribute("aria-invalid")) validarCampo(confirmacion);
});

registro.addEventListener("submit", (evento) => {
  const invalidos = campos.filter((campo) => !validarCampo(campo));
  if (invalidos.length) {
    evento.preventDefault();
    invalidos[0].focus();
  }
});

document.getElementById("abrir-registro").hidden = false;
window.addEventListener("hashchange", () => cambiarPantalla(true));
cambiarPantalla(false);
