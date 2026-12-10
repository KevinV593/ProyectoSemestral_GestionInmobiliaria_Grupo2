const control = document.getElementById("mostrar-clave");
const campo = document.getElementById(control.getAttribute("aria-controls"));

control.hidden = false;
control.addEventListener("click", () => {
  const visible = campo.type === "password";
  campo.type = visible ? "text" : "password";
  control.textContent = visible ? "Ocultar" : "Mostrar";
  control.setAttribute("aria-pressed", String(visible));
});
