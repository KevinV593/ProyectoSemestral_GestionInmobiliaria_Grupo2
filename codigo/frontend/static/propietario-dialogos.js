const dialogo = document.createElement("dialog");
dialogo.className = "portal-dialogo";
dialogo.setAttribute("aria-labelledby", "titulo-dialogo-portal");
document.body.append(dialogo);

function prepararRegistroContrato(formulario) {
  const {propiedad, modalidad, inicio, fin} = formulario.elements;
  const bloque = formulario.querySelector("[data-anticresis]");
  const actualizarModalidad = () => {
    bloque.hidden = modalidad.value !== "anticresis";
    for (const campo of bloque.querySelectorAll("input")) {
      campo.disabled = bloque.hidden;
      campo.required = !bloque.hidden;
    }
  };
  const actualizarPropiedad = () => {
    const seleccion = propiedad.selectedOptions[0];
    formulario.querySelector("[data-estado-propiedad]").textContent = seleccion?.dataset.estado || "";
    const codigo = seleccion?.dataset.codigo;
    const hereda = [...modalidad.options].some(opcion => opcion.value && opcion.value === codigo);
    for (const opcion of modalidad.options) opcion.disabled = hereda && opcion.value !== codigo;
    if (hereda) modalidad.value = codigo;
    formulario.querySelector("[data-aviso-modalidad]").textContent = hereda
      ? "La modalidad se toma de la propiedad."
      : "";
    actualizarModalidad();
  };
  const actualizarVigencia = () => { fin.min = inicio.value; };
  propiedad.addEventListener("change", actualizarPropiedad);
  modalidad.addEventListener("change", actualizarModalidad);
  inicio.addEventListener("input", actualizarVigencia);
  actualizarPropiedad();
  actualizarVigencia();
}

function validarArchivoContrato(documento) {
  documento.accept = ".pdf,application/pdf";
  documento.addEventListener("change", () => {
    const archivo = documento.files[0];
    let error = "";
    if (archivo && !/\.pdf$/i.test(archivo.name)) error = "Selecciona un archivo PDF.";
    if (archivo?.size > 10 * 1024 * 1024) error = "El PDF debe pesar como máximo 10 MB.";
    documento.setCustomValidity(error);
  });
}

function prepararRevision(formulario) {
  if (!formulario) return;
  const registro = formulario.hasAttribute("data-registro-contrato");
  if (registro) prepararRegistroContrato(formulario);
  const renovacion = formulario.hasAttribute("data-renovacion");
  validarArchivoContrato(formulario.elements.documento);
  const cancelar = formulario.querySelector("[data-cancelar]");
  let urlPDF;
  function liberarPDF() {
    if (urlPDF) URL.revokeObjectURL(urlPDF);
    urlPDF = null;
  }
  const guardar = formulario.querySelector('button[type="submit"]');
  const campos = [...formulario.querySelectorAll("label[for]")];
  const titulo = formulario.previousElementSibling.querySelector("h1");
  const tituloOriginal = titulo.textContent;
  const pie = guardar.parentElement;
  const edicion = [...formulario.children].filter((elemento) => elemento !== pie && !elemento.hasAttribute("data-resumen-vigencia") && elemento.type !== "hidden");
  const revision = document.createElement("dl");
  revision.className = "portal-datos mb-4";
  revision.hidden = true;
  pie.before(revision);
  const corregir = document.createElement("button");
  corregir.type = "button";
  corregir.className = "btn btn-outline-secondary";
  corregir.textContent = "Volver y corregir";
  corregir.hidden = true;
  guardar.before(corregir);
  guardar.textContent = "Revisar datos";
  formulario.closest("dialog")?.addEventListener("close", liberarPDF, {once: true});
  corregir.addEventListener("click", () => {
    liberarPDF();
    cancelar.hidden = false;
    edicion.forEach((elemento) => { elemento.hidden = false; });
    revision.hidden = true;
    corregir.hidden = true;
    titulo.textContent = tituloOriginal;
    guardar.textContent = "Revisar datos";
    guardar.focus();
  });
  formulario.addEventListener("submit", (evento) => {
    if (!revision.hidden) return;
    evento.preventDefault();
    revision.replaceChildren();
    if (renovacion) {
      const inicio = formulario.elements.nueva_fecha_inicio.value;
      const inicioSalida = formulario.querySelector("[data-inicio-renovado]");
      inicioSalida.textContent = inicio ? inicio.split("-").reverse().join("/") : inicioSalida.dataset.inicioActual;
      const fin = formulario.elements.nueva_fecha_fin.value;
      const salida = formulario.querySelector("[data-fin-renovado]");
      salida.textContent = fin ? fin.split("-").reverse().join("/") : inicio ? "Sin fecha de fin" : salida.dataset.finActual;
    }
    for (const etiqueta of campos) {
      const campo = etiqueta.control;
      if (!campo || campo.disabled || (renovacion && ["nueva_fecha_inicio", "nueva_fecha_fin"].includes(campo.name))) continue;
      let valor = campo.value;
      if (campo instanceof HTMLSelectElement) valor = campo.value && campo.selectedOptions[0]?.textContent;
      if (campo.type === "file") valor = campo.files[0]?.name;
      if (campo.type === "checkbox") valor = campo.checked ? "Sí" : "No";
      if (registro && campo.name === "fin" && !valor) valor = "Sin fecha de fin";
      if (!valor) continue;
      const par = document.createElement("div");
      const nombre = document.createElement("dt");
      const dato = document.createElement("dd");
      nombre.textContent = etiqueta.textContent.replace(/:$/, "");
      dato.textContent = valor;
      if (campo.type === "file" && campo.files[0]) {
        const enlace = document.createElement("a");
        urlPDF = URL.createObjectURL(campo.files[0].slice(0, campo.files[0].size, "application/pdf"));
        enlace.href = urlPDF;
        enlace.target = "_blank";
        enlace.rel = "noopener";
        enlace.textContent = "Ver PDF";
        dato.append(enlace);
      }
      par.append(nombre, dato);
      revision.append(par);
    }
    edicion.forEach((elemento) => { elemento.hidden = true; });
    revision.hidden = false;
    corregir.hidden = false;
    cancelar.hidden = true;
    titulo.textContent = renovacion ? "Revisar datos de la renovación" : "Revisar datos del contrato";
    guardar.textContent = renovacion ? "Confirmar y guardar renovación" : "Confirmar y guardar";
    corregir.focus();
  });
}

prepararRevision(document.querySelector("[data-revisar-contrato]"));

document.addEventListener("click", async (evento) => {
  const enlace = evento.target.closest("a[data-dialogo-portal]");
  if (!enlace || evento.defaultPrevented || evento.button !== 0 ||
      evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return;
  if (typeof dialogo.showModal !== "function") return;
  evento.preventDefault();
  try {
    const respuesta = await fetch(enlace.href, {mode: "same-origin"});
    if (!respuesta.ok || respuesta.redirected) throw new Error("Formulario no disponible");
    const pagina = new DOMParser().parseFromString(await respuesta.text(), "text/html");
    const contenido = pagina.querySelector("[data-formulario-portal]");
    if (!contenido) throw new Error("Formulario no disponible");
    contenido.querySelector("h1").id = "titulo-dialogo-portal";
    const cerrar = document.createElement("button");
    cerrar.type = "button";
    cerrar.className = "btn-close";
    cerrar.setAttribute("aria-label", "Cerrar");
    cerrar.addEventListener("click", () => dialogo.close());
    contenido.querySelector("header").append(cerrar);
    dialogo.replaceChildren(contenido);
    prepararRevision(contenido.querySelector("[data-revisar-contrato]"));
    dialogo.showModal();
    contenido.dispatchEvent(new CustomEvent("portal:formulario", {bubbles: true}));
    dialogo.addEventListener("close", () => enlace.focus(), {once: true});
    contenido.querySelector("[data-cancelar]").addEventListener("click", (e) => {
      e.preventDefault();
      dialogo.close();
    });
  } catch {
    location.assign(enlace.href);
  }
});
