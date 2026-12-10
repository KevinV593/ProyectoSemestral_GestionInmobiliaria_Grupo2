const alta = document.querySelector("[data-alta-propiedad]");
const pasoContrato = alta?.querySelector("[data-paso-contrato]");

if (pasoContrato) {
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
    if (!adjuntar.checked) guardar.textContent = "Registrar propiedad";
    else if (amoblado.value === "si") guardar.textContent = "Guardar y continuar a Inventario";
    else guardar.textContent = "Registrar propiedad y contrato";
  }

  function mostrarPaso(esContrato, enfocar = false) {
    pasoPropiedad.hidden = esContrato;
    pasoContrato.hidden = !esContrato;
    continuar.hidden = esContrato;
    atras.hidden = !esContrato;
    guardar.hidden = !esContrato;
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
  // La tecla Intro avanza al contrato desde el primer paso.
  alta.addEventListener("submit", (evento) => {
    if (pasoContrato.hidden) {
      evento.preventDefault();
      mostrarPaso(true, true);
    }
  });
  mostrarPaso(pasoContrato.dataset.tieneErrores === "si" && pasoPropiedad.dataset.tieneErrores !== "si");
}
