function prepararDano(raiz) {
  const panel = raiz.querySelector("[data-dano]");
  if (!panel) return;
  const {propiedad, bien, descripcion, factura} = panel.closest("form").elements;
  const tipos = panel.querySelector("[data-tipo]");
  const zonas = panel.querySelector("[data-zonas]");
  const tipo = tipos.querySelector("select");
  const zona = zonas.querySelector("select");
  const instalacion = panel.querySelector("[data-instalacion]");
  const opciones = [...bien.options].slice(1);
  const original = bien.value;
  const vinculada = panel.dataset.vinculado === "si";
  if (!vinculada && [...propiedad.options].some(o => o.value === panel.dataset.propiedad)) {
    propiedad.value = panel.dataset.propiedad;
  }
  tipos.hidden = zonas.hidden = false;
  function disponibles() {
    return opciones.filter(o => o.dataset.propiedad === propiedad.value &&
      (!panel.dataset.inventario || propiedad.value !== panel.dataset.propiedad || o.dataset.inventario === panel.dataset.inventario));
  }
  function filtrarBienes() {
    const anterior = bien.value;
    bien.replaceChildren(new Option("Selecciona un bien", ""), ...disponibles().filter(o => !zona.value || o.dataset.zona === zona.value));
    bien.value = [...bien.options].some(o => o.value === anterior) ? anterior : "";
  }
  function cargarZonas(preseleccion) {
    const nombres = new Map(disponibles().map(o => [o.dataset.zona, o.dataset.nombreZona]));
    zona.replaceChildren(new Option("Todas las zonas", ""), ...[...nombres].map(([id, nombre]) => new Option(nombre, id)));
    zona.value = nombres.has(preseleccion) ? preseleccion : "";
    filtrarBienes();
  }
  function cambiarTipo() {
    const esBien = tipo.value === "bien";
    panel.querySelector("[data-bienes]").hidden = !esBien;
    bien.disabled = !esBien;
    bien.required = esBien;
    instalacion.hidden = esBien;
  }
  cargarZonas(vinculada ? "" : panel.dataset.zona);
  if (original) bien.value = original;
  tipo.value = vinculada && !original ? "instalacion" : "bien";
  cambiarTipo();
  propiedad.addEventListener("change", () => cargarZonas(""));
  zona.addEventListener("change", filtrarBienes);
  tipo.addEventListener("change", cambiarTipo);
  instalacion.querySelector("button").addEventListener("click", () => {
    const texto = [...instalacion.querySelectorAll("input")].map(c => c.value.trim()).filter(Boolean).join(" · ");
    if (texto && !descripcion.value.split("\n").includes(texto)) descripcion.value = [descripcion.value.trim(), texto].filter(Boolean).join("\n");
    descripcion.focus();
  });
  factura.accept = ".pdf,application/pdf";
  factura.addEventListener("change", () => {
    const archivo = factura.files[0];
    factura.setCustomValidity(archivo && (!/\.pdf$/i.test(archivo.name) || archivo.size > 10 * 1024 * 1024)
      ? "Adjunta un PDF de hasta 10 MB." : "");
  });
}
prepararDano(document);
document.addEventListener("portal:formulario", evento => prepararDano(evento.target));
