function prepararInforme(raiz) {
  const panel = raiz.querySelector("[data-informe]");
  if (!panel) return;
  const form = panel.closest("form");
  const {propiedad, mes, respaldo, administrador} = form.elements;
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
  if (!reservas) return;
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
  form.addEventListener("submit", async evento => {
    evento.preventDefault();
    if (boton.disabled) return;
    const datos = new FormData(form);
    datos.set("reservas", JSON.stringify([...filas.children].map(fila =>
      Object.fromEntries([...fila.querySelectorAll("[data-campo]")].map(campo => [campo.dataset.campo, campo.value]))
    )));
    boton.disabled = agregar.disabled = true;
    aviso.hidden = false;
    aviso.textContent = "Guardando informe y reservas…";
    try {
      const respuesta = await fetch(form.action, {method: "POST", body: datos});
      const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
      if (respuesta.redirected && new URL(respuesta.url).pathname === panel.dataset.lista) {
        const informe = [...pagina.querySelectorAll("[data-id-informe]")]
          .find(tarjeta => tarjeta.dataset.administrador === administrador.value.trim());
        const destino = new URL(respuesta.url);
        if (informe) destino.hash = "informe-" + informe.dataset.idInforme;
        location.assign(destino.href);
        return;
      }
      const errores = [...pagina.querySelectorAll("[data-formulario-portal] form .errorlist")];
      aviso.textContent = errores.map(error => error.textContent.trim()).join(" ") ||
        "No se pudo confirmar el guardado. Consulta Movimientos antes de volver a intentarlo.";
    } catch {
      aviso.textContent = "Se interrumpió la conexión. Consulta Movimientos antes de volver a intentarlo.";
    }
    boton.disabled = agregar.disabled = false;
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
