# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Las normas del proyecto (entorno, pruebas, reglas del código, archivos generados y qué hacer al terminar un cambio) están
en AGENTS.md, que se carga entero con la línea siguiente. Este archivo solo añade lo que allí no está.

@AGENTS.md

Más a fondo, cuando haga falta: `docs/arquitectura.md` (el juego por dentro), `docs/reglas_de_codigo.md` (la regla de las
excepciones) y la parte 2 de `README.md` (el protocolo del servidor, compilar y publicar).

## Órdenes que no están en AGENTS.md

Una sola prueba:

```bat
.venv\Scripts\python.exe herramientas\probar_rapido.py pruebas\test_formato.py::test_euros_en_singular_y_en_plural
```

Lo mismo que comprueba GitHub Actions en cada PR (`.github/workflows/pruebas.yml`):

```bat
.venv\Scripts\python.exe -m ruff check --select E9,F63,F7,F82 .
.venv\Scripts\python.exe -m pytest pruebas\test_arquitectura.py pruebas\test_orden_de_partida.py pruebas\test_importaciones.py pruebas\test_formato.py pruebas\test_versiones_en_un_sitio.py -q
.venv\Scripts\python.exe herramientas\probar_rapido.py -n 4 -- -m "unit and not red and not slow"
```

Ruff sin `--select` enseña más de mil avisos antiguos. La orden que tiene que pasar siempre es la de arriba.

Sin ventana, voz ni sonido, jugar un día entero y ver los fallos del camino, y revisar la configuración del servidor
(`--opciones` explica todas; el servidor solo necesita Python):

```bat
.venv\Scripts\python.exe herramientas\simular_dias.py 1
.venv\Scripts\python.exe -m servidor --comprobar
```

## Cómo encaja todo

- Pantallas: `App` (`juego/app.py`) lleva una pila. Los menús, los diálogos y los cuadros de texto de `juego/menus.py`, y
  también `Partida`, son pantallas con `al_entrar`, `tecla(ev)` y `actualizar(dt)`. Solo la de arriba recibe las teclas y
  el tiempo. Cada fotograma es una llamada a `App.paso(dt)`, y el `robot` de las pruebas llama a lo mismo.
- Partida: `juego/partida.py` junta 102 clases que comparten el mismo `self` y crea en `p.sis` los casi doscientos
  subsistemas de la lista `MODULOS` de `juego/subsistemas.py`. Lo nuevo va en un subsistema.
- Datos: `mundo.cargar_datos()` lee `data/datos`, pone encima los mods, traduce los textos y llama a
  `configurar_modulos(d)`, que llena las tablas globales de cada módulo y los `Ajustes` (`juego/ajustes.py`). Las reglas
  las leen en cada momento, y todo el proceso comparte las mismas.
- Sonido: `audio_al.crear()` elige entre el mezclador clásico (`juego/audio.py`) y el envolvente con OpenAL
  (`juego/audio_al.py`). Los sonidos de serie no son grabaciones: los calcula `sintesis.generar()`. Añadir uno toca
  `juego/sintesis.py` (y subir `VERSION_CACHE`), `juego/catalogo_sonidos.py`, los packs y `SONIDOS` en `pruebas/cuentas.py`.
- En línea hay dos sistemas distintos. El servidor dedicado está en `servidor/`, no importa nada de `juego/`, y su otra
  mitad es `juego/enlinea.py`. Jugar con amigos es `juego/red.py` y `juego/online.py`.
- Protocolo del servidor dedicado: lo nuevo no sube la versión. Se anuncia en `SABE` (`juego/enlinea.py`) y en `FUNCIONES`
  (`servidor/nucleo.py`), y el juego pregunta con `p.sv_sabe("...")` antes de usarlo.
- Mundo del servidor: sale de `servidor/mundo.json`. Al cambiar armas, vehículos, localidades, lugares o misiones hay que
  rehacerlo con `herramientas/exportar_mundo_servidor.py`.
- Código fuente y juego compilado: en el código fuente, los datos, los mods, las partidas y las opciones son JSON legible;
  el compilado los lleva cifrados y con otra extensión (`.pbd`, `.pbm`, `.pbs`, `.pbc`). Se leen siempre con
  `cifrado.leer_json`, que entiende las dos formas.

## Todo lo que toca una mecánica nueva

Para copiar: `juego/huida_agua.py` es un ejemplo corto. `juego/mascaras.py` además guarda cosas del jugador, en
`juego/estado_calle_cielo.py`. Los datos de los dos están en `data/datos/calle_cielo.json`.

1. El módulo `juego/<nombre>.py`: la clase `Subsistema` con `@registrar`, sus `Ajustes` y una función
   `opciones(si_no, lista_p, D)`. Su nombre se añade a `MODULOS` en `juego/subsistemas.py`.
2. Lo que guarda del jugador: un `Estado` en `juego/estado_<tema>.py`, creado en `Jugador` (`juego/entidades.py`).
3. Los datos: la sección en un archivo de `data/datos`, su clave en la tupla `SECCIONES_*` de ese archivo y el módulo
   importado en `configurar_modulos`, para que sus `Ajustes` existan cuando se ponen al día (las dos cosas, en
   `juego/mundo.py`), y el formulario en `editor/esquema_*.py`.
4. La opción: su valor de serie en `POR_DEFECTO` y sus valores en `OPCIONES` (`juego/config.py`), el módulo en su sección
   de `juego/opciones_mas.py` y, si cambia las reglas del juego, su clave en `FOTO` (`juego/opciones_dep.py`). No va en
   `juego/menus_opciones.py`, donde ya no cabe nada.
5. La prueba, con `robot` y las ayudas de `pruebas/ayudas/`.
6. El manual, las novedades y las traducciones, como dice AGENTS.md.

## Archivos llenos

En la 1.8.10 estos archivos están en su tope de líneas o les quedan cinco o menos: `juego/misiones.py`,
`juego/menus_opciones.py`, `juego/partida.py`, `juego/enlinea.py`, `juego/alcaldia.py`, `juego/constructor.py`,
`juego/honrado.py` y `servidor/nucleo.py`. Antes de añadirles algo hay que sacar otra cosa a otro módulo. Los topes están en
`pruebas/test_arquitectura.py`.

## El port del Mac (`macos/`)

Esta copia es un fork con un port propio para macOS. Se trabaja en la rama `macos`; `main` es la del original, tal cual.

La regla que lo sostiene todo: **no se edita ningún archivo del original**. El original recibe decenas de commits al día, y así
unirse con él no da conflictos. Lo que en el Mac va de otra manera se sustituye al cargar cada módulo, desde `macos/`
(`@sustituye`, `@envuelve`, `pon` y `@al_cargar`, explicados en `macos/enganche.py`). Son nuestros `macos/`, `jugar.command`,
`pruebas/test_macos.py`, `.github/README.md` (la portada del fork) y los flujos `mac.yml`, `sincronizar.yml` y `publicar.yml`. La
única excepción es este `CLAUDE.md`; si choca, se queda el nuestro.

Los `.bat` no sirven aquí. Preparar, jugar, las pruebas del port y las rápidas del original con el port puesto, y la aplicación:

```sh
macos/preparar.sh pruebas
./jugar.command
.venv/bin/python -m pytest pruebas/test_macos.py
PYTEST_ADDOPTS="-p macos.plugin_pruebas" .venv/bin/python herramientas/probar_rapido.py -n 5 -- -m "unit and not red and not slow"
.venv/bin/python macos/compilar.py --comprobar
```

### Unirse con el original

Lo hace solo `.github/workflows/sincronizar.yml`, dos veces al día: une la última **versión publicada** del original (su última
etiqueta `v…`, no lo que haya en su rama), si las pruebas pasan en un Mac. Si no puede, abre una incidencia. A mano, con todo
confirmado antes en git:

```sh
.venv/bin/python macos/sincronizar.py
.venv/bin/python macos/revisar.py
.venv/bin/python macos/revisar.py --aceptar
```

- `revisar.py` dice qué ha cambiado el original en lo que el port sustituye y qué código nuevo solo vale para Windows. Con
  `--aceptar` se da por mirado, pero solo después de mirarlo de verdad. Cada sitio, con lo que pasa en el Mac, está en
  `macos/revisado.json`: `cambiada`, `vale`, `no se usa` o `falta`.
- Lo que el original traiga a `macos/` cuenta como conflicto, aunque para git no lo sea: de esa carpeta salen los programas que en
  GitHub tienen la clave o pueden escribir en el repositorio, y ahí no se ejecuta nada del original.
- Al sustituir algo nuevo: el cambio en su módulo de `macos/`, su prueba en `pruebas/test_macos.py` y `revisar.py --aceptar`.
- Las pruebas del original que solo valen en Windows se saltan con su motivo en `macos/pruebas_de_windows.json`.
- `sincronizar.py` y `revisar.py` necesitan el Python del juego: con uno más antiguo no saben leer su código.

### La aplicación y sus actualizaciones

- `macos/compilar.py` construye `dist/mac/Puerto Bravo.app`: el código de aquí, su Python y los **datos del ZIP que el original
  publica para Windows** con esa versión, comprobados con su firma. No salen de `data/` de este repositorio.
- La aplicación no escribe dentro de sí misma. Partidas, opciones, mods y componentes están en
  `~/Library/Application Support/Puerto Bravo/data`, y `macos/aplicacion.py` la pone al día al abrir una versión nueva. Para el juego
  es el juego compilado (`sys.frozen`); lo que solo se sustituye ahí lleva `solo_app=True`.
- El juego se actualiza desde las publicaciones de este fork (`REPOSITORIO` y `CLAVE_PUBLICA`, en `macos/__init__.py`); los
  componentes, desde las del original, con su clave. Lo primero está en `macos/actualizar.py`; lo segundo no se toca.
- `publicar.yml` publica solo cada versión que aún no lo esté: al subir algo a `macos` y tras unir una del original. **Para publicar
  un cambio nuestro** hay que subir en uno `revision` en `macos/original.json` (1.8.10 pasa a 1.8.10.1) y contarlo en
  `macos/novedades.json`, con esa versión como clave y los textos en `es`, `en` y `de`. Sin eso solo se pasan las pruebas.
- Un solo Mac prueba y construye (`mac.yml`), porque GitHub tiene pocos libres. La aplicación queda guardada con el nombre del árbol de
  git del que sale, y solo se publica si ese árbol es el de la rama.
- Si no hay un Mac libre, GitHub cancela el trabajo sin empezarlo. No es un fallo: el flujo se lanza otra vez él solo, durante unas seis
  horas. Si ni así, abre una incidencia y vuelve a empezar la próxima vez que toque.
- Los textos que dice el port y no están en el juego van en `tr()` y, traducidos, en `macos/textos.py`.

### Al trabajar

- El código y los comentarios, en español, como todo el proyecto. Lo que se escribe para quien mantiene el fork (informes,
  avisos, incidencias) va en alemán.
- No abras el juego ni la aplicación con ventana y sonido sin avisar: le quitarían la voz del lector de pantalla y el foco a quien esté
  usando ese Mac. Para probar en silencio, `SDL_VIDEODRIVER=dummy` y, en las opciones, `vol_maestro` y `voz_volumen` a cero, en una copia de la
  carpeta o, con la aplicación, con otro `HOME`.
- Jugar desde el código e instalar componentes cambia archivos versionados de `data/`. No van en ningún commit nuestro.

## Avisos

- `pruebas/test_183_packs_extendidos.py` reescribe cuatro archivos versionados, en
  `componentes_extra/mod_rocaviva/_paquete/` y `componentes_extra/mod_new_calder/_paquete/`, porque esos mods han cambiado
  desde que se publicaron como componentes. Si salen en `git status` tras pasar pruebas, no van con tu cambio.
- AGENTS.md habla de la `VERSION_RED` de `juego/red.py`: ahora se llama `VERSION_AMIGOS`.
- Las cifras de los documentos se quedan atrás: `docs/arquitectura.md` dice unos 290 módulos en `juego/` y hay 650. Cuenta
  en el código antes de citarlas.

## Estado del trabajo

Archivo local de quien trabaja en esta copia; no forma parte del proyecto:

@ARBEITSSTAND.md
