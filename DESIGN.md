# Experts Iberia · Sistema de diseño

Guía corta para que cualquier página nueva del hub (o cualquier cambio que pidas a Claude) salga coherente con el resto. Los estilos compartidos viven en `assets/css/hub.css`; cada página solo añade lo que es suyo.

## Idea

**Lo que viene, primero.** El hub sirve para saber qué sesión hay, qué ha salido y qué se mueve alrededor de cada herramienta. Cada página abre con información real (la próxima sesión, el último lanzamiento, la última noticia), no con decoración.

Una sola audacia por página: en las portadas es la **ruta de las próximas dos semanas**, una línea con nodos hexagonales que coloca cada sesión en su día, como un recorrido de marketing automation. El resto de la página es tranquilo y ordenado.

## Color

Solo colores de Jakala. Las variables están en `:root` de `hub.css`.

| Variable | Hex | Uso |
|---|---|---|
| `--navy` | `#040066` | Titulares, campos de color, botón principal, pie |
| `--signal` | `#1941fa` | Enlaces, foco, elementos interactivos, nodos activos |
| `--red` | `#f00a0a` | Solo «ahora / nuevo / hoy». Solo sobre blanco. Nunca de fondo grande |
| `--paper` | `#ffffff` | Fondo |
| `--mist` | `#eef1fb` | Superficies secundarias y cabeceras de página |
| `--sky` | `#8caaff` | Acentos sobre fondo navy |
| `--text` / `--text-2` / `--text-3` | `#1a1840` / `#4a4a63` / `#6b6b80` | Texto, texto secundario, metadatos |

Colores de áreas de formación (`--a-*`): solo como color de datos (chips, filetes de la izquierda), nunca decorativos.

## Tipografía

Una sola familia, **Archivo** variable (peso 100–900 y anchura 62–125 %), alojada en `assets/fonts/` (sin Google Fonts: carga más rápida y sin enviar la IP de nadie a terceros).

- **Titulares**: anchura expandida (`--wide`, 112 %), peso 800, interletraje ajustado.
- **Cifras** (días, horas, recuentos): condensada (`--narrow`, 72 %), peso 700, cifras tabulares (`.num`).
- **Texto**: anchura normal, 16 px / 1,6, líneas de 75 caracteres como máximo.
- Escala: 13 · 14 · 16 · 19 · 24 · 32 · 44 · display (48–96).

## Reglas

- Etiquetas en minúscula de frase. Nada de mayúsculas con espaciado ni rótulos encima de cada título.
- Sin «→» pegado a botones y enlaces; el texto dice lo que hace («Ver todas las sesiones»).
- Numeración (01, 02…) solo si el contenido es de verdad una secuencia.
- El hexágono es un **nodo**: marca puntos en rutas y cronologías. La malla hexagonal aparece una vez, en la cabecera de las portadas.
- Esquinas: superficies rectas; solo chips, interruptores y botones de idioma son redondeados.
- Movimiento: un único momento en la carga (la ruta se dibuja) y transiciones que responden a una acción (abrir, filtrar). Nada de tarjetas que suben al pasar el ratón. Siempre se respeta `prefers-reduced-motion`.
- Nada que rote solo: los carruseles automáticos se sustituyen por listas que se ven enteras.

## Chroco

La mascota del grupo. Va siempre sobre fondo claro, en la cabecera de las portadas de cada herramienta, con sus cuatro estados (normal, dudando, idea, contento) y el saludo al pasar el ratón. No se recolorea ni se deforma. Las imágenes actuales miden unos 200 px: si se rehacen, conviene exportarlas al doble (≈ 520 px de alto) para que se vean nítidas en pantallas retina.

## Componentes compartidos (`hub.css`)

`hub-top` (cabecera con marca, navegación y idioma) · `hub-foot` (pie) · `wrap` (contenedor) · `btn` · `chip` · `pill` (GA, beta, early access) · `page-head` y `stat` (cabecera de páginas interiores) · `empty` · controles de filtro (`search`, `switch`, `select`, `seg`) · utilidades `num`, `hex`, `sr-only`.

## Al crear una página nueva

1. Enlaza `assets/css/hub.css` y copia la cabecera y el pie de una página hermana.
2. Usa las variables; si necesitas un color o tamaño nuevo, añádelo aquí y en `hub.css`, no en la página.
3. Añade la página a `PAGES` en `scripts/build_site.py` y a la comprobación del workflow.
