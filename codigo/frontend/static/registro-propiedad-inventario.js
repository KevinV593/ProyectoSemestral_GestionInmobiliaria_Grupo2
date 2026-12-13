function prepararAlta(alta) {
  if (!alta) return;
  prepararInfraestructura(alta);
  prepararConfirmacion(alta);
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
    guardar.textContent = adjuntar.checked ? "Revisar propiedad y contrato" : "Revisar propiedad";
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
  mostrarPaso(pasoContrato.dataset.tieneErrores === "si" && pasoPropiedad.dataset.tieneErrores !== "si");
}

function prepararConfirmacion(alta) {
  const edicion = alta.querySelector("[data-edicion-alta]");
  const revision = alta.querySelector("[data-confirmacion-alta]");
  const guardar = alta.querySelector("[data-guardar]");
  const cabecera = alta.closest(".alta-propiedad").querySelector("header");
  const titulo = cabecera.querySelector("h1");
  const descripcion = cabecera.querySelector("p");
  const textoInicial = descripcion.textContent;
  guardar.textContent = "Revisar propiedad";
  titulo.tabIndex = -1;

  alta.addEventListener("submit", evento => {
    if (!revision.hidden) {
      // Solo el envío confirmado llega al servidor, incluso ante un doble clic.
      revision.querySelector("[data-confirmar]").disabled = true;
      return;
    }
    evento.preventDefault();
    for (const destino of revision.querySelectorAll("[data-resumen]")) {
      const campo = alta.elements.namedItem(destino.dataset.resumen);
      let valor = campo instanceof HTMLSelectElement ? campo.selectedOptions[0].text : campo.value;
      if (campo.name === "superficie_m2") valor += " m²";
      if (campo.name === "valor_adquisicion") {
        valor = "USD " + Number(valor).toLocaleString("es-EC", {maximumFractionDigits: 2});
      }
      destino.textContent = valor;
    }
    const etiquetas = revision.querySelector("[data-etiquetas]");
    etiquetas.replaceChildren();
    for (const campo of alta.querySelectorAll("[data-cantidad], [data-extra]:checked")) {
      if (campo.dataset.cantidad && !(campo.valueAsNumber > 0)) continue;
      const etiqueta = document.createElement("span");
      etiqueta.textContent = campo.dataset.extra || cantidadInfraestructura(campo);
      etiquetas.append(etiqueta);
    }
    const contrato = revision.querySelector("[data-contrato-resumen]");
    contrato.hidden = !alta.elements.adjuntar_contrato?.checked;
    if (!contrato.hidden) {
      const modalidad = alta.elements.namedItem("contrato-modalidad");
      contrato.textContent = "Contrato adjunto · " + modalidad.selectedOptions[0].text;
      if (alta.elements.namedItem("contrato-amoblado").value === "si") {
        contrato.textContent += " · Continúa a inventario al guardar";
      }
    }
    edicion.hidden = true;
    revision.hidden = false;
    titulo.textContent = "Confirmar nueva propiedad";
    descripcion.textContent = "Revisa el resumen de la información antes de registrar el inmueble.";
    titulo.focus();
  });

  revision.querySelector("[data-corregir]").addEventListener("click", () => {
    revision.hidden = true;
    edicion.hidden = false;
    titulo.textContent = "Nueva propiedad";
    descripcion.textContent = textoInicial;
    guardar.focus();
  });
}

function cantidadInfraestructura(campo) {
  const nombre = campo.dataset.cantidad;
  return campo.value + " " + (campo.valueAsNumber === 1 ? nombre.slice(0, -1) : nombre);
}

function prepararInfraestructura(alta) {
  const editor = alta.querySelector("[data-editor-infra]");
  const resumen = alta.elements.infraestructura;
  const detalle = editor.querySelector("[data-detalle]");
  const texto = detalle.querySelector("input");
  if (editor.dataset.restaurar !== "si") texto.value = resumen.value;
  editor.querySelector("[name=infra_editor]").value = "si";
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
        partes.push(cantidadInfraestructura(campo));
      }
    }
    for (const campo of editor.querySelectorAll("[data-extra]:checked")) partes.push(campo.dataset.extra);
    if (texto.value.trim()) partes.push(texto.value.trim());
    resumen.value = partes.join(", ");
  });
}
prepararAlta(document.querySelector("[data-alta-propiedad]"));
document.addEventListener("portal:formulario", evento => prepararAlta(evento.target.querySelector("[data-alta-propiedad]")));
