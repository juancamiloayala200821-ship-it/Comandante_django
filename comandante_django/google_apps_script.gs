/*
  ENVÍO DE CORREOS CON TU GMAIL POR HTTPS (funciona aunque la red bloquee el correo normal)

  PASOS (una sola vez):
  1. Entra con tu Gmail a https://script.google.com y pulsa "Nuevo proyecto".
  2. Borra lo que haya y pega TODO este archivo.
  3. Cambia CLAVE_SECRETA por un texto inventado por ti (ejemplo: Ferretería2026) y guárdalo (Ctrl+S).
  4. Arriba a la derecha: Implementar > Nueva implementación > engranaje > "Aplicación web".
        Ejecutar como:            Yo
        Quién tiene acceso:       Cualquier persona
     Pulsa "Implementar" y autoriza (Revisar permisos > tu cuenta > Avanzado > "Ir a ... (no seguro)" > Permitir).
  5. Copia la "URL de la aplicación web" (termina en /exec).
  6. En el proyecto abre config/correo.py y agrega estas dos líneas con TUS datos:
        APPS_SCRIPT_URL = 'https://script.google.com/macros/s/XXXXXXXX/exec'
        APPS_SCRIPT_TOKEN = 'la misma CLAVE_SECRETA del paso 3'
*/

const CLAVE_SECRETA = 'Ferretería2026';

function doPost(e) {
  try {
    const d = JSON.parse(e.postData.contents);
    if (d.token !== CLAVE_SECRETA) {
      return responder({ ok: false, error: 'La clave secreta no coincide' });
    }
    const opciones = { name: 'Ferretería El Comandante' };
    if (d.html) { opciones.htmlBody = d.html; }
    MailApp.sendEmail(d.to, d.subject, d.body, opciones);
    return responder({ ok: true });
  } catch (err) {
    return responder({ ok: false, error: String(err) });
  }
}

function responder(objeto) {
  return ContentService.createTextOutput(JSON.stringify(objeto))
    .setMimeType(ContentService.MimeType.JSON);
}
