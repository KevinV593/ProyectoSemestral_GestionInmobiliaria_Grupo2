function prepararMovimiento(raiz) {
  const panel = raiz.querySelector("[data-movimiento]");
  if (!panel) return;
  const {propiedad, fecha, concepto, comprobante} = panel.closest("form").elements;
  const mes = panel.dataset.mes;
  const inicial = panel.dataset.vinculado === "no";
  if (inicial && [...propiedad.options].some(o => o.value === panel.dataset.inmueble)) {
    propiedad.value = panel.dataset.inmueble;
  }
  if (/^\d{4}-(0[1-9]|1[0-2])$/.test(mes)) {
    const [anio, numeroMes] = mes.split("-").map(Number);
    const ultimo = new Date(anio, numeroMes, 0).getDate();
    fecha.min = mes + "-01";
    fecha.max = mes + "-" + ultimo;
    const hoy = new Date();
    if (inicial && !fecha.value) {
      fecha.value = hoy.getFullYear() === anio && hoy.getMonth() + 1 === numeroMes
        ? mes + "-" + String(hoy.getDate()).padStart(2, "0") : fecha.min;
    }
    const etiqueta = panel.querySelector("[data-periodo-form]");
    const periodo = document.querySelector(".mov-periodo");
    function mostrarPeriodo() {
      etiqueta.textContent = periodo?.dataset.periodo === mes && periodo.dataset.inmueble === propiedad.value
        ? periodo.textContent : new Intl.DateTimeFormat("es-EC", {month:"long", year:"numeric"}).format(new Date(anio, numeroMes - 1, 1));
    }
    mostrarPeriodo();
    propiedad.addEventListener("change", mostrarPeriodo);
  }
  concepto.setAttribute("list", "conceptos-movimiento");
  comprobante.accept = ".pdf,application/pdf";
  comprobante.addEventListener("change", () => {
    const archivo = comprobante.files[0];
    comprobante.setCustomValidity(archivo && (!/\.pdf$/i.test(archivo.name) || archivo.size > 10 * 1024 * 1024)
      ? "Selecciona un PDF de hasta 10 MB." : "");
  });
}
prepararMovimiento(document);
document.addEventListener("portal:formulario", e => prepararMovimiento(e.target));
