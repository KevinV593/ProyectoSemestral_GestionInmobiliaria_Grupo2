function prepararInforme(raiz) {
  const panel = raiz.querySelector("[data-informe]");
  if (!panel) return;
  const form = panel.closest("form");
  const {propiedad, mes, respaldo, administrador, csrfmiddlewaretoken} = form.elements;
  if (panel.dataset.vinculado === "no") {
    if ([...propiedad.options].some(o => o.value === panel.dataset.propiedad)) propiedad.value = panel.dataset.propiedad;
    if (panel.dataset.mes) mes.value = panel.dataset.mes;
  }
  const estado = panel.querySelector("[data-estado]");
  function mostrarEstado() {
    estado.textContent = propiedad.selectedOptions[0]?.dataset.estado || "";
    estado.hidden = !estado.textContent;
  }
  mostrarEstado();
  propiedad.addEventListener("change", mostrarEstado);
  const sugerencias = panel.querySelector("datalist");
  for (const nombre of new Set([...document.querySelectorAll("[data-id-informe]")].map(el => el.dataset.administrador))) {
    sugerencias.append(new Option(nombre, nombre));
  }
  administrador.setAttribute("list", sugerencias.id);
  respaldo.accept = ".pdf,application/pdf";
  respaldo.addEventListener("change", () => {
    const f = respaldo.files[0];
    respaldo.setCustomValidity(f && (!/\.pdf$/i.test(f.name) || f.size > 10 * 1024 * 1024) ? "Selecciona un PDF de hasta 10 MB." : "");
  });
  const reservas = panel.querySelector("[data-reservas]");
  if (!reservas && panel.dataset.consulta !== "si") return;
  if (reservas) reservas.hidden = false;
  const filas = reservas?.querySelector("[data-filas]");
  const agregar = reservas?.querySelector("[data-agregar]");
  agregar?.addEventListener("click", () => {
    const fila = reservas.querySelector("template").content.firstElementChild.cloneNode(true);
    filas.append(fila);
    const entrada = fila.querySelector("[data-campo=entrada]");
    entrada.addEventListener("input", () => { fila.querySelector("[data-campo=salida]").min = entrada.value; });
    fila.querySelector("[data-quitar]").addEventListener("click", () => { fila.remove(); agregar.focus(); });
    entrada.focus();
  });
  const boton = form.querySelector("[type=submit]");
  const aviso = panel.querySelector("[data-aviso]");
  const consultar = panel.querySelector("[data-consultar]");
  let idInforme;
  let destino;
  async function enviar(url, datos) {
    const r = await fetch(url, {method: "POST", body: datos});
    if (!r.ok) throw Error("No se pudo confirmar el envío.");
    const pagina = new DOMParser().parseFromString(await r.text(), "text/html");
    if (!r.redirected && pagina.querySelector("[data-formulario-portal] form .errorlist")) {
      const error = new Error([...pagina.querySelectorAll("form .errorlist")].map(e => e.textContent.trim()).join(" "));
      error.corregible = true;
      throw error;
    }
    if (!r.redirected || new URL(r.url).pathname !== panel.dataset.lista) throw Error("Respuesta de guardado inesperada.");
    return {pagina, url: r.url};
  }
  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (boton.disabled) return;
    boton.disabled = true;
    if (agregar) agregar.disabled = true;
    const datos = new FormData(form);
    const pendientes = [...filas?.children || []].filter(f => !f.dataset.guardada);
    const cabecera = panel.querySelector("[data-cabecera]");
    cabecera.disabled = respaldo.disabled = true;
    pendientes.forEach(f => { f.disabled = true; });
    aviso.hidden = false;
    aviso.textContent = "Guardando informe y reservas…";
    try {
      if (!idInforme) {
        const resultado = await enviar(form.action, datos);
        destino = resultado.url;
        consultar.href = destino;
        consultar.hidden = false;
        const tarjeta = [...resultado.pagina.querySelectorAll("[data-id-informe]")].find(el => el.dataset.administrador === administrador.value.trim());
        if (!tarjeta) throw Error("El informe se guardó, pero no se pudo identificar para asociar sus reservas.");
        idInforme = tarjeta.dataset.idInforme;
      }
      for (const fila of pendientes) {
        const datosReserva = new FormData();
        datosReserva.set("csrfmiddlewaretoken", csrfmiddlewaretoken.value);
        datosReserva.set("informe", idInforme);
        for (const campo of fila.querySelectorAll("[data-campo]")) datosReserva.set(campo.dataset.campo, campo.value);
        await enviar(panel.dataset.reserva, datosReserva);
        fila.dataset.guardada = "si";
        fila.querySelector("[data-quitar]").textContent = "Guardada";
      }
      location.assign(destino + "#informe-" + idInforme);
    } catch (error) {
      const cantidad = filas?.querySelectorAll("[data-guardada]").length || 0;
      aviso.textContent = (idInforme ? "Informe guardado. Reservas guardadas: " + cantidad + ". " : "") + error.message;
      if (error.corregible) {
        cabecera.disabled = respaldo.disabled = Boolean(idInforme);
        for (const fila of pendientes) fila.disabled = Boolean(fila.dataset.guardada);
        boton.disabled = false;
        if (agregar) agregar.disabled = false;
        if (idInforme) boton.textContent = "Guardar reservas pendientes";
      } else {
        aviso.textContent += " Revisa Movimientos antes de repetir el envío.";
      }
    }
  });
}
prepararInforme(document);
document.addEventListener("portal:formulario", e => prepararInforme(e.target));

const informeSolicitado = /^#informe-\d+$/.test(location.hash) && document.querySelector(location.hash);
if (informeSolicitado?.classList?.contains("modal")) {
  bootstrap.Modal.getOrCreateInstance(informeSolicitado).show();
  informeSolicitado.addEventListener("hidden.bs.modal", () => {
    history.replaceState(null, "", location.pathname + location.search);
    document.querySelector('[data-bs-target="#' + informeSolicitado.id + '"]')?.focus();
  }, {once: true});
}
