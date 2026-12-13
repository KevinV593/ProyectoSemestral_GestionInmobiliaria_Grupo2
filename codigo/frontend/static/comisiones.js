function prepararComision(raiz) {
  const panel = raiz.querySelector("[data-form-comision]");
  if (!panel) return;
  const formulario = panel.closest("form");
  const {propiedad, mes, porcentaje, base} = formulario.elements;
  const seleccion = document.querySelector("[data-seleccion]");
  if (panel.dataset.vinculado === "no") {
    if ([...propiedad.options].some(o => o.value === panel.dataset.inmueble)) propiedad.value = panel.dataset.inmueble;
    if (mes && panel.dataset.mes) mes.value = panel.dataset.mes;
    if (seleccion && seleccion.dataset.seleccion === propiedad.value) {
      if (porcentaje && seleccion.dataset.tasa) porcentaje.value = seleccion.dataset.tasa;
      if (base && seleccion.dataset.base) base.value = seleccion.dataset.base;
    }
  }
  // El diálogo contextual aplica exclusivamente al inmueble y mes que se están consultando.
  if (!seleccion || seleccion.dataset.seleccion !== propiedad.value) return;
  function fijar(campo) {
    const oculto = document.createElement("input");
    oculto.type = "hidden";
    oculto.name = campo.name;
    oculto.value = campo.value;
    campo.after(oculto);
    campo.disabled = true;
  }
  fijar(propiedad);
  if (mes) mes.readOnly = true;
  formulario.addEventListener("submit", async evento => {
    evento.preventDefault();
    const boton = formulario.querySelector("[type=submit]");
    if (boton.disabled) return;
    boton.disabled = true;
    const aviso = panel.querySelector("[role=alert]");
    try {
      const respuesta = await fetch(formulario.action, {method: "POST", body: new FormData(formulario)});
      if (respuesta.redirected && new URL(respuesta.url).pathname === panel.dataset.listado) {
        location.assign(location.href);
        return;
      }
      const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
      const errores = [...pagina.querySelectorAll("form .errorlist")].map(el => el.textContent.trim());
      aviso.textContent = errores.join(" ") || "No se pudo confirmar la operación. Consulta el período antes de volver a intentarlo.";
      boton.disabled = errores.length === 0;
    } catch {
      aviso.textContent = "No se pudo confirmar el guardado. Consulta el período antes de repetir la operación.";
    }
    aviso.hidden = false;
  });
}
prepararComision(document);
document.addEventListener("portal:formulario", evento => prepararComision(evento.target));
