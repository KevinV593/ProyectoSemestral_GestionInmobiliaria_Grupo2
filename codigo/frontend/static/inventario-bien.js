function iniciarOpcionesBien(raiz) {
  const campos = raiz.querySelector(".inventario-bien");
  if (!campos) return;
  const bien = campos.closest("form");
  const articulo = bien.elements.nombre;
  const nuevoArticulo = campos.querySelector("[data-nuevo-articulo]");
  const nuevaZona = campos.querySelector("[data-nueva-zona]");

  function abrir(tipo, origen) {
    const plantilla = bien.parentElement.querySelector("[data-panel-" + tipo + "]");
    const panel = plantilla.content.firstElementChild.cloneNode(true);
    bien.after(panel);
    bien.hidden = true;
    function volver() {
      panel.remove();
      bien.hidden = false;
      origen.focus();
    }
    panel.querySelector("[data-volver]").addEventListener("click", volver);
    panel.querySelector("input, select").focus();
    return {panel, volver};
  }

  nuevoArticulo.hidden = false;
  nuevoArticulo.addEventListener("click", () => {
    const {panel, volver} = abrir("articulo", nuevoArticulo);
    const entrada = panel.elements.articulo;
    const lista = panel.querySelector("[data-coincidencias]");
    const existentes = [...bien.querySelector("#nombres-cosas").options].map(o => o.value);
    const normalizar = texto => texto.trim().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
    function elegir(nombre) {
      articulo.value = nombre;
      volver();
      articulo.focus();
    }
    function buscar() {
      entrada.setCustomValidity("");
      lista.replaceChildren();
      const termino = normalizar(entrada.value);
      if (!termino) return;
      const similares = existentes.filter(nombre => normalizar(nombre).includes(termino));
      for (const nombre of similares.slice(0, 8)) {
        const boton = document.createElement("button");
        boton.type = "button";
        boton.className = "btn btn-sm btn-outline-secondary";
        boton.textContent = nombre;
        boton.addEventListener("click", () => elegir(nombre));
        lista.append(boton);
      }
      if (!similares.length) lista.textContent = "Sin coincidencias.";
    }
    entrada.value = articulo.value;
    entrada.addEventListener("input", buscar);
    buscar();
    panel.addEventListener("submit", e => {
      e.preventDefault();
      const nombre = entrada.value.trim();
      if (!nombre) {
        entrada.setCustomValidity("Escribe el nombre del artículo.");
        entrada.reportValidity();
        return;
      }
      elegir(existentes.find(item => normalizar(item) === normalizar(nombre)) || nombre);
    });
  });

  nuevaZona?.addEventListener("click", async evento => {
    if (evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return;
    evento.preventDefault();
    const {panel, volver} = abrir("zona", nuevaZona);
    const {inventario, tipo, numero, otro} = panel.elements;
    const guardar = panel.querySelector("button:not([type])");
    const aviso = panel.querySelector("[role=alert]");
    guardar.disabled = true;
    function mostrarError(texto) {
      aviso.hidden = false;
      aviso.textContent = texto;
    }
    function nombreZona() {
      if (tipo.value === "Otra") return otro.value.trim();
      return tipo.value === "Dormitorio" ? "Dormitorio " + numero.value : tipo.value;
    }
    function actualizar() {
      numero.parentElement.hidden = numero.disabled = tipo.value !== "Dormitorio";
      otro.parentElement.hidden = otro.disabled = tipo.value !== "Otra";
      numero.required = !numero.disabled;
      otro.required = !otro.disabled;
      panel.querySelector("output").textContent = nombreZona();
    }
    panel.addEventListener("input", actualizar);
    actualizar();
    try {
      const r = await fetch(nuevaZona.href);
      if (!r.ok || r.redirected) throw Error();
      const pagina = new DOMParser().parseFromString(await r.text(), "text/html");
      const opciones = pagina.querySelector("[data-formulario-portal] select[name=inventario]");
      if (!opciones) throw Error();
      const inicial = opciones.value;
      inventario.replaceChildren(...opciones.options);
      inventario.value = inicial;
      const fijo = new URL(bien.action).searchParams.get("inventario");
      if (fijo) { inventario.value = fijo; inventario.disabled = true; }
      guardar.disabled = false;
    } catch {
      mostrarError("No se pudieron cargar los inventarios. Cancela y vuelve a intentarlo.");
      return;
    }
    panel.addEventListener("submit", async e => {
      e.preventDefault();
      if (guardar.disabled) return;
      const nombre = nombreZona();
      if (!nombre || !inventario.value) return mostrarError("Selecciona el inventario y completa el nombre.");
      const cancelar = panel.querySelector("[data-volver]");
      guardar.disabled = cancelar.disabled = true;
      let guardada = false;
      try {
        const datos = new FormData();
        datos.set("csrfmiddlewaretoken", bien.elements.csrfmiddlewaretoken.value);
        datos.set("inventario", inventario.value);
        datos.set("nombre", nombre);
        const r = await fetch(nuevaZona.href, {method: "POST", body: datos});
        if (!r.ok || !r.redirected || new URL(r.url).pathname !== nuevaZona.dataset.destino) {
          throw Error();
        }
        guardada = true;
        const anterior = new Set([...bien.elements.zona.options].map(o => o.value));
        const actualizado = await fetch(bien.action);
        if (!actualizado.ok || actualizado.redirected) throw Error();
        const pagina = new DOMParser().parseFromString(await actualizado.text(), "text/html");
        const opciones = pagina.querySelector(".inventario-bien select[name=zona]");
        if (!opciones) throw Error();
        const nuevas = [...opciones.options].filter(o => o.value && !anterior.has(o.value));
        bien.elements.zona.replaceChildren(...opciones.options);
        bien.elements.zona.value = nuevas.length === 1 ? nuevas[0].value : "";
        volver();
        bien.elements.zona.focus();
      } catch {
        mostrarError(guardada ? "Zona guardada. Vuelve al inventario para actualizar las zonas." : "No se pudo confirmar el guardado. Comprueba el inventario antes de repetirlo.");
        cancelar.disabled = false;
      }
    });
  });
}

iniciarOpcionesBien(document);
document.addEventListener("portal:formulario", e => iniciarOpcionesBien(e.target));
