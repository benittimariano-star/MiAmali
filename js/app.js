/* Mi Amali - catálogo. Lee window.MI_AMALI (datos/productos.js) y arma la página. */
(function () {
  "use strict";

  var datos = window.MI_AMALI || { config: {}, productos: [] };
  var config = datos.config || {};
  var productos = datos.productos || [];
  var WHATSAPP = String(config.whatsapp || "543454127398").replace(/\D/g, "");
  var MARCA = config.marca || "Mi Amali";

  var $ = function (id) { return document.getElementById(id); };

  function precio(n) {
    return "$" + Number(n).toLocaleString("es-AR");
  }

  function linkWhatsApp(texto) {
    return "https://wa.me/" + WHATSAPP + "?text=" + encodeURIComponent(texto);
  }

  function mensajeProducto(p) {
    return "Hola " + MARCA + "! Quiero consultar por: " + p.nombre + " (" + precio(p.precio) + "). ¿Está disponible?";
  }

  function el(tag, clases, texto) {
    var e = document.createElement(tag);
    if (clases) e.className = clases;
    if (texto != null) e.textContent = texto;
    return e;
  }

  function numeroLindo(n) {
    // 543454127398 -> +54 345 412-7398
    var m = /^54(\d{3})(\d{3})(\d{4})$/.exec(n);
    return m ? "+54 " + m[1] + " " + m[2] + "-" + m[3] : "+" + n;
  }

  /* ---------- WhatsApp general ---------- */
  var general = linkWhatsApp("Hola " + MARCA + "! Quiero consultar por sus tejidos.");
  ["wa-cabecera", "wa-portada", "wa-pie"].forEach(function (id) {
    var a = $(id);
    if (a) a.href = general;
  });
  $("wa-numero").textContent = numeroLindo(WHATSAPP);

  /* ---------- Portada: fotos enmarcadas ---------- */
  var contenedorPortada = $("portada-fotos");
  var elegidos = (config.destacados && config.destacados.length
    ? config.destacados.map(function (id) { return productos.filter(function (p) { return p.id === id; })[0]; }).filter(Boolean)
    : productos.filter(function (p) { return p.fotos[0].alto >= p.fotos[0].ancho; })
  ).slice(0, 3);
  ["a", "b", "c"].forEach(function (letra, i) {
    var p = elegidos[i];
    if (!p) return;
    var fig = el("figure", "foto-marco foto-marco--" + letra);
    var img = el("img");
    img.src = p.fotos[0].mini; img.alt = ""; img.decoding = "async";
    fig.appendChild(img);
    contenedorPortada.appendChild(fig);
  });
  if (!contenedorPortada.children.length) contenedorPortada.hidden = true;

  /* ---------- Tarjetas ---------- */
  var grilla = $("grilla");
  if (!productos.length) $("vacio").hidden = false;

  function etiquetaPrecio(p) {
    var tag = el("div", "precio-tag");
    tag.innerHTML = '<svg class="precio-tag__hilo" viewBox="0 0 22 28" aria-hidden="true"><path d="M11 28 C11 14 3 12 3 6 C3 2 7 0 11 2"/></svg>';
    var cuerpo = el("span", "precio-tag__cuerpo");
    cuerpo.appendChild(el("span", "precio-tag__texto", precio(p.precio)));
    tag.appendChild(cuerpo);
    return tag;
  }

  productos.forEach(function (p, idx) {
    var f = p.fotos[0];
    var card = el("article", "tarjeta");

    var botonFoto = el("button", "tarjeta__foto");
    botonFoto.type = "button";
    botonFoto.setAttribute("aria-label", "Ver fotos de " + p.nombre);
    var img = el("img");
    img.src = f.mini; img.width = f.ancho; img.height = f.alto;
    img.alt = p.nombre + ", tejido al crochet";
    img.decoding = "async";
    if (idx > 2) img.loading = "lazy";
    botonFoto.appendChild(img);
    if (p.etiqueta) botonFoto.appendChild(el("span", "tarjeta__etiqueta", p.etiqueta));
    if (p.fotos.length > 1) botonFoto.appendChild(el("span", "tarjeta__fotos-extra", p.fotos.length + " fotos"));
    botonFoto.addEventListener("click", function () { abrirVisor(p, botonFoto); });
    card.appendChild(botonFoto);
    card.appendChild(etiquetaPrecio(p));

    var cuerpo = el("div", "tarjeta__cuerpo");
    cuerpo.appendChild(el("h3", null, p.nombre));
    if (p.descripcion) cuerpo.appendChild(el("p", "tarjeta__desc", p.descripcion));
    var wa = el("a", "boton", "Consultar");
    wa.href = linkWhatsApp(mensajeProducto(p));
    wa.target = "_blank"; wa.rel = "noopener";
    wa.setAttribute("aria-label", "Consultar por " + p.nombre + " por WhatsApp");
    cuerpo.appendChild(wa);
    card.appendChild(cuerpo);
    grilla.appendChild(card);
  });

  /* ---------- Visor ---------- */
  var visor = $("visor"), visorImg = $("visor-img"), visorMinis = $("visor-minis");
  var actual = null, indice = 0, origen = null;

  function mostrar(i) {
    var fotos = actual.fotos;
    indice = (i + fotos.length) % fotos.length;
    var f = fotos[indice];
    visorImg.src = f.grande;
    visorImg.width = f.anchoGrande; visorImg.height = f.altoGrande;
    visorImg.alt = actual.nombre + ", foto " + (indice + 1) + " de " + fotos.length;
    Array.prototype.forEach.call(visorMinis.children, function (b, k) {
      if (k === indice) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current");
    });
  }

  function abrirVisor(p, disparador) {
    actual = p; origen = disparador;
    $("visor-titulo").textContent = p.nombre;
    $("visor-precio").textContent = precio(p.precio);
    $("visor-desc").textContent = p.descripcion || "";
    $("visor-desc").hidden = !p.descripcion;
    $("visor-wa").href = linkWhatsApp(mensajeProducto(p));
    visorMinis.innerHTML = "";
    p.fotos.forEach(function (f, k) {
      var b = el("button", "visor__mini"); b.type = "button";
      b.setAttribute("aria-label", "Ver foto " + (k + 1));
      var im = el("img"); im.src = f.mini; im.alt = "";
      b.appendChild(im);
      b.addEventListener("click", function () { mostrar(k); });
      visorMinis.appendChild(b);
    });
    var varias = p.fotos.length > 1;
    $("visor-ant").hidden = !varias; $("visor-sig").hidden = !varias; visorMinis.hidden = !varias;
    mostrar(0);
    if (typeof visor.showModal === "function") visor.showModal(); else visor.setAttribute("open", "");
  }

  function cerrar() {
    if (visor.close) visor.close(); else visor.removeAttribute("open");
    if (origen) origen.focus();
  }

  $("visor-cerrar").addEventListener("click", cerrar);
  $("visor-ant").addEventListener("click", function () { mostrar(indice - 1); });
  $("visor-sig").addEventListener("click", function () { mostrar(indice + 1); });
  visor.addEventListener("click", function (e) { if (e.target === visor) cerrar(); });
  visor.addEventListener("keydown", function (e) {
    if (!actual || actual.fotos.length < 2) return;
    if (e.key === "ArrowLeft") mostrar(indice - 1);
    if (e.key === "ArrowRight") mostrar(indice + 1);
  });
})();
