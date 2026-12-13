// La ficha recibe el inmueble. Cada ruta de operación proporciona sus campos
// Django con las opciones autorizadas, el token CSRF y la acción de guardado.
async function mostrarFormulario(enlace) {
  try {
    const respuesta = await fetch(enlace.href, {mode: "same-origin"});
    if (!respuesta.ok || respuesta.redirected) return;
    const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
    const formulario = pagina.querySelector("[data-formulario-portal] form");
    if (!formulario) return;
    const esEstado = enlace.dataset.operacion === "estado";
    const reemplazar = formulario.elements.namedItem("reemplazar");
    if (reemplazar && !enlace.hasAttribute("data-permite-reemplazo")) {
      reemplazar.disabled = true;
      reemplazar.closest(".mb-3").hidden = true;
    }
    const campo = formulario.elements.namedItem(esEstado ? "estado" : "propietario");
    campo.labels[0].textContent = esEstado ? "Nuevo estado o modalidad" : "Nuevo titular";
    formulario.querySelector("[data-cancelar]").remove();
    formulario.querySelector("[type=submit]").textContent = esEstado ? "Guardar estado" : "Guardar titularidad";
    formulario.className = "formulario-modalidad";
    enlace.replaceWith(formulario);
  } catch {
    // El enlace original permite abrir el mismo formulario como página.
  }
}
document.querySelectorAll(".gestion-modalidad [data-operacion]").forEach(mostrarFormulario);
