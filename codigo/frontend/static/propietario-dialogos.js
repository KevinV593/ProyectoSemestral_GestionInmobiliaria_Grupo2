const dialogo = document.createElement("dialog");
dialogo.className = "portal-dialogo";
dialogo.setAttribute("aria-labelledby", "titulo-dialogo-portal");
document.body.append(dialogo);

function prepararRevision(formulario) {
  if (!formulario) return;
  const guardar = formulario.querySelector('button[type="submit"]');
  const campos = [...formulario.querySelectorAll("label[for]")];
  const titulo = formulario.previousElementSibling.querySelector("h1");
  const tituloOriginal = titulo.textContent;
  const pie = guardar.parentElement;
  const edicion = [...formulario.children].filter((elemento) => elemento !== pie && elemento.type !== "hidden");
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
  corregir.addEventListener("click", () => {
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
    for (const etiqueta of campos) {
      const campo = formulario.elements.namedItem(etiqueta.control?.name);
      if (!campo) continue;
      let valor = campo.value;
      if (campo instanceof HTMLSelectElement) valor = campo.value && campo.selectedOptions[0]?.textContent;
      if (campo.type === "file") valor = campo.files[0]?.name;
      if (campo.type === "checkbox") valor = campo.checked ? "Sí" : "No";
      if (!valor) continue;
      const par = document.createElement("div");
      const nombre = document.createElement("dt");
      const dato = document.createElement("dd");
      nombre.textContent = etiqueta.textContent.replace(/:$/, "");
      dato.textContent = valor;
      par.append(nombre, dato);
      revision.append(par);
    }
    edicion.forEach((elemento) => { elemento.hidden = true; });
    revision.hidden = false;
    corregir.hidden = false;
    titulo.textContent = "Revisar datos del contrato";
    guardar.textContent = "Confirmar y guardar";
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
