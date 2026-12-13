function prepararAlta(alta) {
  if (!alta) return;
  prepararInfraestructura(alta);
  const pasoContrato = alta.querySelector("[data-paso-contrato]");

  if (!pasoContrato) return;
  const pasoPropiedad = alta.querySelector("[data-paso-propiedad]");
  const adjuntar = pasoContrato.querySelector("#adjuntar-contrato");
  const campos = pasoContrato.querySelector("#datos-contrato");
  const continuar = alta.querySelector("[data-siguiente]");
  const atras = alta.querySelector("[data-anterior]");
  const guardar = alta.querySelector("[data-guardar]");
  const estado = alta.elements.namedItem("estado");
  const modalidad = alta.elements.namedItem("contrato-modalidad");
  const montoAnticresis = alta.elements.namedItem("contrato-monto_anticresis");
  const amoblado = alta.elements.namedItem("contrato-amoblado");
  const avisoModalidad = alta.querySelector("[data-modalidad-heredada]");
  const modalidades = new Set([...modalidad.options].map((opcion) => opcion.value).filter(Boolean));
  let modalidadAsignada = false;

  function actualizarContrato() {
    campos.hidden = !adjuntar.checked;
    campos.disabled = !adjuntar.checked || pasoContrato.hidden;
    const hereda = modalidades.has(estado.value);
    if (hereda) modalidad.value = estado.value;
    else if (modalidadAsignada) modalidad.value = "";
    modalidad.disabled = hereda;
    avisoModalidad.hidden = !hereda;
    modalidadAsignada = hereda;
    montoAnticresis.readOnly = modalidad.value === "renta_fija";
    if (montoAnticresis.readOnly) montoAnticresis.value = "0";
    if (!adjuntar.checked) guardar.textContent = "Guardar propiedad";
    else if (amoblado.value === "si") guardar.textContent = "Guardar y continuar a Inventario";
    else guardar.textContent = "Registrar propiedad y contrato";
  }

  function mostrarPaso(esContrato, enfocar = false) {
    pasoPropiedad.hidden = esContrato;
    pasoContrato.hidden = !esContrato;
    continuar.hidden = esContrato;
    atras.hidden = !esContrato;
    guardar.hidden = !esContrato && adjuntar.checked;
    actualizarContrato();
    if (enfocar) (esContrato ? pasoContrato : pasoPropiedad).querySelector("h2").focus();
  }

  continuar.addEventListener("click", () => {
    if (alta.reportValidity()) mostrarPaso(true, true);
  });
  atras.addEventListener("click", () => mostrarPaso(false, true));
  adjuntar.addEventListener("change", actualizarContrato);
  estado.addEventListener("change", actualizarContrato);
  modalidad.addEventListener("change", actualizarContrato);
  amoblado.addEventListener("change", actualizarContrato);
  mostrarPaso(pasoContrato.dataset.tieneErrores === "si" && pasoPropiedad.dataset.tieneErrores !== "si");
}

function prepararInfraestructura(alta) {
  const editor = alta.querySelector("[data-editor-infra]");
  const resumen = alta.elements.infraestructura;
  const detalle = editor.querySelector("[data-detalle]");
  const texto = detalle.querySelector("input");
  // Un envío rechazado por Django puede traer una descripción escrita a mano.
  texto.value = resumen.value;
  detalle.hidden = !texto.value;
  editor.hidden = false;
  editor.querySelector("[data-agregar]").addEventListener("click", () => {
    detalle.hidden = false;
    texto.focus();
  });
  resumen.addEventListener("input", () => {
    for (const campo of editor.querySelectorAll("[data-cantidad]")) campo.value = "0";
    for (const campo of editor.querySelectorAll("[data-extra]")) campo.checked = false;
    texto.value = resumen.value;
  });
  editor.addEventListener("input", () => {
    const partes = [];
    for (const campo of editor.querySelectorAll("[data-cantidad]")) {
      if (campo.valueAsNumber > 0) {
        const nombre = campo.dataset.cantidad;
        partes.push(campo.value + " " + (campo.valueAsNumber === 1 ? nombre.slice(0, -1) : nombre));
      }
    }
    for (const campo of editor.querySelectorAll("[data-extra]:checked")) partes.push(campo.dataset.extra);
    if (texto.value.trim()) partes.push(texto.value.trim());
    resumen.value = partes.join(", ");
  });
}
prepararAlta(document.querySelector("[data-alta-propiedad]"));
document.addEventListener("portal:formulario", evento => prepararAlta(evento.target.querySelector("[data-alta-propiedad]")));
