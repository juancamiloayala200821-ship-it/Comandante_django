/* Accesibilidad de Ferretería El Comandante: tema claro/oscuro, daltonismo, contraste,
   tamaño de texto y ayudas de lectura. Guarda las preferencias en el navegador (localStorage). */
(function () {
  'use strict';
  var CLAVE = 'comandante_a11y';
  var porDefecto = { tema: 'claro', daltonismo: 'normal', texto: 0, contraste: false,
                     legible: false, enlaces: false, movimiento: true };
  var raiz = document.documentElement;
  var sistemaOscuro = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;

  function leer() {
    try { return Object.assign({}, porDefecto, JSON.parse(localStorage.getItem(CLAVE) || '{}')); }
    catch (e) { return Object.assign({}, porDefecto); }
  }
  function guardar() { try { localStorage.setItem(CLAVE, JSON.stringify(config)); } catch (e) {} }
  var config = leer();

  function temaResuelto() {
    if (config.tema === 'auto') { return (sistemaOscuro && sistemaOscuro.matches) ? 'oscuro' : 'claro'; }
    return config.tema === 'oscuro' ? 'oscuro' : 'claro';
  }
  function atributo(nombre, valor) {
    if (valor === null) { raiz.removeAttribute(nombre); } else { raiz.setAttribute(nombre, valor); }
  }
  function aplicar() {
    atributo('data-tema', temaResuelto());
    atributo('data-daltonismo', config.daltonismo !== 'normal' ? config.daltonismo : null);
    atributo('data-contraste', config.contraste ? 'alto' : null);
    atributo('data-texto', config.texto > 0 ? String(config.texto) : null);
    atributo('data-legible', config.legible ? '1' : null);
    atributo('data-enlaces', config.enlaces ? '1' : null);
    atributo('data-movimiento', config.movimiento ? null : '0');
  }
  aplicar();                                  // antes de pintar: así no hay parpadeo al cambiar de página

  /* ---- interfaz (se crea cuando la página ya cargó) ---- */
  var panel, btnAbrir, btnTema, anuncio;

  function anunciar(texto) { if (anuncio) { anuncio.textContent = ''; anuncio.textContent = texto; } }

  function cambiar(clave, valor, mensaje) {
    config[clave] = valor; guardar(); aplicar(); sincronizar();
    if (mensaje) { anunciar(mensaje); }
    window.dispatchEvent(new CustomEvent('a11y:cambio'));
  }

  function sincronizar() {
    if (!panel) { return; }
    panel.querySelectorAll('[data-grupo]').forEach(function (b) {
      var activo = String(config[b.getAttribute('data-grupo')]) === b.getAttribute('data-valor');
      b.setAttribute('aria-pressed', activo ? 'true' : 'false');
    });
    panel.querySelectorAll('input[data-interruptor]').forEach(function (c) {
      c.checked = !!config[c.getAttribute('data-interruptor')];
    });
    panel.querySelector('#a11yDaltonismo').value = config.daltonismo;
    var oscuro = temaResuelto() === 'oscuro';
    btnTema.textContent = oscuro ? '☀️' : '🌙';
    btnTema.setAttribute('aria-label', oscuro ? 'Activar modo claro' : 'Activar modo oscuro');
    btnTema.setAttribute('title', oscuro ? 'Modo claro' : 'Modo oscuro');
  }

  function abrir(abierto) {
    panel.hidden = !abierto;
    btnAbrir.setAttribute('aria-expanded', abierto ? 'true' : 'false');
    if (abierto) { panel.querySelector('button, select, input').focus(); } else { btnAbrir.focus(); }
  }

  function construir() {
    var caja = document.createElement('div');
    caja.className = 'a11y-flotante';
    caja.innerHTML =
      '<button type="button" class="a11y-btn" id="a11yTema"></button>' +
      '<button type="button" class="a11y-btn" id="a11yAbrir" aria-label="Opciones de accesibilidad" ' +
      'title="Accesibilidad" aria-expanded="false" aria-controls="a11yPanel">♿</button>';

    panel = document.createElement('section');
    panel.id = 'a11yPanel'; panel.className = 'a11y-panel'; panel.hidden = true;
    panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-labelledby', 'a11yTitulo');
    panel.innerHTML =
      '<div class="a11y-cabecera"><h2 id="a11yTitulo">Accesibilidad</h2>' +
      '<button type="button" class="a11y-cerrar" id="a11yCerrar" aria-label="Cerrar opciones">✕</button></div>' +

      '<h3>Tema</h3><div class="a11y-opciones" role="group" aria-label="Tema">' +
      '<button type="button" class="a11y-opcion" data-grupo="tema" data-valor="claro">☀️ Claro</button>' +
      '<button type="button" class="a11y-opcion" data-grupo="tema" data-valor="oscuro">🌙 Oscuro</button>' +
      '<button type="button" class="a11y-opcion" data-grupo="tema" data-valor="auto">🖥️ Automático</button></div>' +

      '<h3>Daltonismo</h3><label class="a11y-oculto" for="a11yDaltonismo">Tipo de daltonismo</label>' +
      '<select id="a11yDaltonismo">' +
      '<option value="normal">Normal (sin ajuste)</option>' +
      '<option value="rojo-verde">Rojo-verde (protanopia / deuteranopia)</option>' +
      '<option value="azul-amarillo">Azul-amarillo (tritanopia)</option>' +
      '<option value="grises">Escala de grises (sin color)</option></select>' +

      '<h3>Tamaño del texto</h3><div class="a11y-opciones" role="group" aria-label="Tamaño del texto">' +
      '<button type="button" class="a11y-opcion" data-grupo="texto" data-valor="0">Normal</button>' +
      '<button type="button" class="a11y-opcion" data-grupo="texto" data-valor="1">Grande</button>' +
      '<button type="button" class="a11y-opcion" data-grupo="texto" data-valor="2">Más grande</button>' +
      '<button type="button" class="a11y-opcion" data-grupo="texto" data-valor="3">Máximo</button></div>' +

      '<h3>Lectura y movimiento</h3>' +
      '<label class="a11y-fila"><span>Alto contraste</span><input type="checkbox" data-interruptor="contraste"></label>' +
      '<label class="a11y-fila"><span>Texto fácil de leer</span><input type="checkbox" data-interruptor="legible"></label>' +
      '<label class="a11y-fila"><span>Subrayar enlaces</span><input type="checkbox" data-interruptor="enlaces"></label>' +
      '<label class="a11y-fila"><span>Permitir animaciones</span><input type="checkbox" data-interruptor="movimiento"></label>' +
      '<button type="button" class="a11y-restablecer" id="a11yRestablecer">Restablecer todo</button>';

    anuncio = document.createElement('div');
    anuncio.className = 'a11y-oculto'; anuncio.setAttribute('aria-live', 'polite');

    document.body.appendChild(caja); document.body.appendChild(panel); document.body.appendChild(anuncio);
    btnTema = caja.querySelector('#a11yTema'); btnAbrir = caja.querySelector('#a11yAbrir');

    btnTema.addEventListener('click', function () {
      var nuevo = temaResuelto() === 'oscuro' ? 'claro' : 'oscuro';
      cambiar('tema', nuevo, nuevo === 'oscuro' ? 'Modo oscuro activado' : 'Modo claro activado');
    });
    btnAbrir.addEventListener('click', function () { abrir(panel.hidden); });
    panel.querySelector('#a11yCerrar').addEventListener('click', function () { abrir(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !panel.hidden) { abrir(false); } });

    panel.querySelectorAll('[data-grupo]').forEach(function (b) {
      b.addEventListener('click', function () {
        var g = b.getAttribute('data-grupo'), v = b.getAttribute('data-valor');
        cambiar(g, g === 'texto' ? parseInt(v, 10) : v, b.textContent.trim() + ' activado');
      });
    });
    panel.querySelector('#a11yDaltonismo').addEventListener('change', function (e) {
      cambiar('daltonismo', e.target.value, 'Daltonismo: ' + e.target.options[e.target.selectedIndex].text);
    });
    panel.querySelectorAll('input[data-interruptor]').forEach(function (c) {
      c.addEventListener('change', function () {
        cambiar(c.getAttribute('data-interruptor'), c.checked,
                c.parentNode.textContent.trim() + (c.checked ? ' activado' : ' desactivado'));
      });
    });
    panel.querySelector('#a11yRestablecer').addEventListener('click', function () {
      config = Object.assign({}, porDefecto); guardar(); aplicar(); sincronizar();
      anunciar('Opciones de accesibilidad restablecidas');
      window.dispatchEvent(new CustomEvent('a11y:cambio'));
    });
    sincronizar();
  }

  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', construir); }
  else { construir(); }

  // tema "automático": sigue al sistema; y las preferencias se sincronizan entre pestañas
  if (sistemaOscuro && sistemaOscuro.addEventListener) {
    sistemaOscuro.addEventListener('change', function () {
      if (config.tema === 'auto') { aplicar(); sincronizar(); window.dispatchEvent(new CustomEvent('a11y:cambio')); }
    });
  }
  window.addEventListener('storage', function (e) {
    if (e.key === CLAVE) { config = leer(); aplicar(); sincronizar(); window.dispatchEvent(new CustomEvent('a11y:cambio')); }
  });
})();
