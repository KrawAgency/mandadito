# Cerrar la base a dos cuentas de Google

Hoy cualquiera con la dirección de la base puede leerla y borrarla. La app y los
scripts ya están listos para identificarse; falta activarlo en Firebase, **en este
orden**, para que nadie se quede fuera. Hasta el paso 5 todo sigue funcionando igual.

1. **Activar Google.** Consola de Firebase, proyecto `compras-visor` →
   Authentication → Sign-in method → Google → Enable → Save.
2. **Autorizar el sitio.** Authentication → Settings → Authorized domains →
   Add domain: `krawagency.github.io`.
3. **Entrar en los dos teléfonos.** En la app: menú ☰ → Entrar con Google.
   Al volver a abrir el menú debe decir "Salir de la cuenta" con el correo.
4. **Clave para la laptop.** Project settings → Service accounts → Generate new
   private key. Guardar el archivo como `C:\dev\mandadito-proceso\clave-firebase.json`.
   Da acceso total a la base: no se comparte, no se sube a GitHub ni a Drive.
   Comprobar con `python tools/verificar.py`.
5. **Cerrar.** Realtime Database → Rules: copiar primero las reglas actuales en un
   archivo, pegar las de abajo con los dos correos en minúsculas y Publish.

```json
{
  "rules": {
    ".read": "auth != null && auth.token.email_verified === true && (auth.token.email === 'CORREO_1' || auth.token.email === 'CORREO_2')",
    ".write": "auth != null && auth.token.email_verified === true && (auth.token.email === 'CORREO_1' || auth.token.email === 'CORREO_2')"
  }
}
```

Los correos van solo en la consola, no en este repo, que es público.

**Comprobar:** los dos teléfonos abren y guardan en la lista, y
`python tools/verificar.py` ya no avisa que la base está abierta.

**Si algo falla:** volver a pegar las reglas anteriores y Publish. Es inmediato y
no toca los datos.
