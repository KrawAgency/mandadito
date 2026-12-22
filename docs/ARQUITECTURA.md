# Arquitectura y decisiones (2026-10-28)

Revisión completa de Mandadito al retomarlo: qué estaba mal, qué se cambió y qué
queda pendiente. Respaldos de cada paso en `C:\dev\mandadito-proceso\respaldos\`.

## Diagnóstico de los datos

Al empezar había 392 registros en `tickets/` (artículos, no tickets), 29
sesiones y 196 filas de catálogo:

- **Importaciones dobles.** Walmart 01/06 y Pachamama 04/06 venían dos veces
  completas (sesión y artículos). Pachamama 12/05, Chedraui P.M. 19/05 y
  Pachamama 19/05 estaban a mano y otra vez en la importación de junio.
- **Precio con dos significados.** A veces era por pieza y a veces el total del
  renglón, y en la captura a mano de algunos días era el precio por kilo.
- **Granel con cantidad 0.** 49 artículos no sumaban en ningún total.
- **Artículos sin ticket.** Nada ligaba un artículo con su sesión. Con dos
  tickets el mismo día en la misma tienda no había forma de separarlos.
- **Tienda equivocada.** Tres tickets de Super Aki estaban como Chedraui P.M.
- **Tiendas sin alta en la app.** Ocean Leader y Multiproteínas tenían datos
  pero no estaban en `CONFIG_TIENDAS`: salían sin etiqueta, y al editar uno se
  cambiaba a Costco.
- **Editar borraba campos.** `editEscribir` reescribía el registro solo con
  los campos del formulario.
- **Orden de fechas.** `DD/MM/AAAA` se ordenaba como texto.

## Qué se hizo

| Cambio | Dónde | Cómo se revierte |
|---|---|---|
| Limpieza del histórico (8 reglas, 346 escrituras) | `tools/limpiar_historico.py` | Respaldos `antes_limpieza_*.json`; bitácoras `limpieza_*.json` |
| Pipeline de tickets por foto | `tools/` | No toca datos hasta `aplicar.py --escribir` |
| 93 fotos extraídas: 56 tickets a Pendientes, 15 grupos descartados (restaurantes, vouchers, copias, recibos) | `mandadito-proceso/borradores` | `pipeline/` se puede borrar sin afectar datos |
| 1 ticket aprobado y aplicado de prueba (Chedraui P.M. 20/10/2026, $61.17) | Firebase | Respaldo `antes_aplicar_*.json` |
| Room Pendientes y 5 arreglos en `index.html` | rama `pipeline-tickets` | Un commit por cambio |

Después de la limpieza: 28 sesiones y 331 artículos. 14 sesiones cuadran al
centavo con sus artículos. De las otras 14, 13 tienen foto en Pendientes y
quedan bien al aprobarlas con "Sustituir". La única que queda sin foto es
Chedraui P.M. del 13/04/2026 ($169.16).

## Sin aprobación por ticket (cambio del mismo día)

Revisar 55 tickets completos era justo el trabajo que se quería quitar. Ahora
`aplicar.py` guarda cada ticket con la mejor lectura y solo pregunta por los
renglones que pueden ser productos distintos y cambian la comparación de
precios. Hay una pregunta por texto de ticket aunque salga en varios tickets:
"MILANESA" aparece en 3 tickets y es una sola pregunta. Del primer lote, 107
renglones tenían confianza baja; casi todos eran variantes menores o nombres
claros con alguna duda menor. Quedaron 7 preguntas reales. Cada respuesta deja
la equivalencia `confirmada`, y ese texto ya no se vuelve a preguntar.

Los tickets ya registrados se sustituyen siempre por la versión de la foto,
que cuadra al centavo. Con eso, las 62 sesiones cuadran con sus artículos.

## Empatar nombres del ticket con el catálogo

Cascada por renglón (`contexto.resolver` y `prompt-extraccion.md`):

1. **Código de barras** en `codigos/` (Walmart, Bodega Aurrera y Costco lo imprimen). Es determinista.
2. **Equivalencia aprendida** `equivalencias/{tienda}/{TEXTO}`. Se ignora si está marcada `ambiguo`.
3. **Producto del catálogo** elegido por la extracción entre los nombres conocidos, con candidatos por similitud (difflib) para la revisión.
4. **Nuevo**, solo si no hay ninguno. `revisar.py` avisa si se parece a uno existente.

Cada aprobación enseña: `aplicar.py` escribe la equivalencia del texto y el
código. Si el mismo texto se aprueba con otro producto ("TOSTADAS" son dos
productos de Salmas, "YOPLAIT KG" dos yogures), se marca `ambiguo` y a partir de
ahí decide el código de barras. Las equivalencias son por tienda porque cada
cadena abrevia distinto. Los códigos son globales.

## Promociones y precio real

El precio que se guarda es por pieza y ya con descuento:
`(importe − descuento) / cantidad`. Los renglones de promo ("COMBINA 2X$13
-55.00", "Multiahorro 3", "3x2") se restan al artículo al que se refieren. Si
una promo abarca varios productos, se reparte en proporción al importe. El
precio de lista y el ahorro quedan en `notas`. El ahorro del ticket va en la
sesión. Las bonificaciones a monedero de Chedraui no restan, porque no bajan el
total pagado.

## Privacidad

- La extracción no transcribe tarjeta, afiliación, autorización, ARQC, RFC del
  cliente ni nombres. `revisar.py` rechaza cualquier texto con 15 a 19 dígitos
  seguidos o con palabras de pago.
- Las fotos se suben a Firebase con esas bandas tapadas en negro: se tapan
  sobre la foto ya derecha y se revisan en `subidas/`. Las imágenes se borran
  de Firebase al aplicar o al purgar los descartados.

## Pendiente (decisiones de Fernando)

1. ~~Publicar la rama `pipeline-tickets` en `main`~~ (hecho el 2026-10-28).
2. ~~Contestar las dudas~~ (hecho el 2026-12-22; 0 abiertas).
   Quedaron guardados también los tickets que no son súper: pintura en Costco
   (3 tickets), la renovación de la membresía (en el ticket del 21/09),
   papelería, farmacia, Oxxo, GoMart y la dulcería Del Sol. Se pueden borrar
   desde Tickets si no deben contar.
3. **Reglas de Firebase abiertas.** Cualquiera con la URL puede leer y
   escribir. La app y los scripts ya saben identificarse (2026-12-22); faltan
   los pasos en la consola, en `docs/SEGURIDAD.md`.
4. **Correr el pipeline cada cierto tiempo.** Hoy es manual en Claude Code. Se
   puede encadenar como `orquestar.py` de NutriLog cuando el flujo se estabilice.
5. **Reinstalar la PWA** en los dos celulares desde la URL nueva (pendiente
   desde el cambio de nombre).

## Lote y revisión del 2026-12-22

22 fotos → 19 tickets y 156 artículos. Quedan 81 sesiones; todas cuadran salvo
Walmart 05/01/2026, por un accesorio devuelto que no se cuenta.

**Error corregido en `aplicar.py`.** Al contestar una duda, la fila nueva del
catálogo podía llevar la misma clave que la fila equivocada, y la limpieza la
borraba en la misma escritura. Se perdieron 6 filas; se repusieron con respaldo
(`antes_reparar_catalogo_*.json`). `verificar.py` lo detecta desde ahora.

**Problemas de la app que se corrigieron en el upgrade:**

| Problema | Ahora |
|---|---|
| "Carne" daba croquetas sabor carne y "Piña" daba espinaca | Palabras completas; lo general toma el producto que más se compra de los que empiezan así, y lo ambiguo pregunta |
| El mejor precio era el mínimo histórico (40 de 120 casos con más de 10% de error) | Último precio con su fecha; los de más de 180 días (90 en fruta y verdura) no ganan si hay recientes |
| El granel se comparaba por importe pagado | Por kilo; el estimado usa el peso que normalmente se compra |
| Sin señal no abría | Copia de la app (`sw.js`) y de los datos en el teléfono |
| Dos teléfonos se pisaban: cada cambio reescribía la lista completa | Se guarda por artículo, con cola para lo hecho sin señal |

El precio de `catalogo/` se dejó como referencia y no se actualiza: la app usa
los tickets, así que mantenerlo al día sería guardar lo mismo dos veces.

## Rediseño de la interfaz (2026-12-22)

Lo que se midió en un celular de 375 px y cómo quedó:

| Problema | Ahora |
|---|---|
| El círculo para tachar medía 17 px, pegado a botones que borraban sin deshacer | Área de 54 px de ancho; quitar está en la ventana del producto y se puede deshacer |
| Textos con contraste de 2.7 a 4.2 | Mínimo 4.5 en claro y oscuro |
| Media pantalla antes del primer producto y seis pestañas | Cuatro secciones; lo demás, en el menú ☰ |
| El botón atrás cerraba la app | Cierra la ventana de arriba o regresa a la sección anterior |
| Resumen abría con el gasto de todo el periodo | Abre con el mes y se cambia tocando la gráfica |

Al terminar de probarlo salieron cinco errores más, ya corregidos:

- **Se perdía el precio corregido.** Si al editar se cambiaban nombre y precio, y
  se elegía cambiar el nombre en todos, solo se guardaba el nombre. Venía de antes.
- **Arrastrar pisaba al otro teléfono.** Se guardaba la lista como estaba al
  empezar a mover: lo quitado mientras tanto regresaba.
- **Registro a mano:** 12 productos que solo están en `tickets/` se podían elegir,
  pero no se asignaban.
- **Dudas** ordenaba las fechas como texto y no avisaba en Tickets si ya estaba abierta.
- **Mantener presionado** un producto podía seleccionar el texto en vez de moverlo.

Probado con una copia de la base (claro, oscuro, sin señal, arrastre con toques
simulados) y leyendo la base real. Falta usarlo en un celular de verdad.

## Cierre del 2026-12-22

- **Publicado en `main`** el upgrade y el rediseño (39f925a). En Chrome la versión
  pública se instala y abre sin red con la lista y los precios guardados.
- **Nombres repetidos:** `unificar_nombres.py --escribir` unificó 23 nombres y
  archivó 29 filas de catálogo en `archivo/unificar_20261222/`; quedan 465. Ningún
  precio, cantidad ni total cambió. Respaldo: `antes_unificar_20261222_153913.json`.

**Pendiente de Fernando:**

1. Cerrar la base (`docs/SEGURIDAD.md`).
2. Abrir y probar la versión nueva en los dos celulares.
3. Decir si son lo mismo: Papa Blanca Alpha/E y a granel, Huevo San Juan y el
   blanco de 30 piezas, Manzana Roja Mediana y a granel. Se juntan con
   `unificar_nombres.py --incluir papa,huevo,manzana` (solo los que confirme).
