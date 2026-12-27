"""Lo que dice esta edición y no está en el juego, en los idiomas de su portada (.github/README.md): español, inglés y alemán.

En el código va en español y dentro de tr(), como todo lo demás; en un idioma que no esté aquí, se dice en inglés."""
from .enganche import envuelve

TEXTOS = {
    "macOS ha abierto Puerto Bravo desde un sitio provisional. Muévelo a la carpeta Aplicaciones y ábrelo desde ahí.": {
        "en": "macOS has opened Puerto Bravo from a temporary location. Move it to the Applications folder and open it from there.",
        "de": "macOS hat Puerto Bravo von einem vorläufigen Ort aus geöffnet. Bewege es in den Ordner Programme und öffne es von dort."},
    "No tienes permiso para cambiar Puerto Bravo en la carpeta donde está. Muévelo a la carpeta Aplicaciones, o a la carpeta Aplicaciones de tu carpeta personal, y vuelve a intentarlo.": {
        "en": "You don't have permission to change Puerto Bravo in the folder it is in. Move it to the Applications folder, or to the Applications folder inside your home folder, and try again.",
        "de": "Du darfst Puerto Bravo in dem Ordner, in dem es liegt, nicht ändern. Bewege es in den Ordner Programme oder in den Ordner Programme in deinem Benutzerordner und versuch es noch einmal."},
    "No se han podido preparar los datos del juego. Comprueba que hay sitio en el disco, unos 3 gigas, y vuelve a abrirlo.": {
        "en": "The game's data could not be set up. Check that there is room on the disk, about 3 gigabytes, and open it again.",
        "de": "Die Daten des Spiels konnten nicht eingerichtet werden. Prüfe, ob auf der Festplatte etwa 3 Gigabyte frei sind, und öffne es noch einmal."},
    "Puerto Bravo ya está abierto. Solo se puede abrir una vez.": {
        "en": "Puerto Bravo is already open. It can only be opened once.",
        "de": "Puerto Bravo ist schon offen. Es lässt sich nur einmal öffnen."},
    "Hay una versión nueva, la {version}, pero necesita macOS {macos} o posterior.": {
        "en": "There is a new version, {version}, but it needs macOS {macos} or later.",
        "de": "Es gibt eine neue Version, {version}, aber sie braucht macOS {macos} oder neuer."},
    "Cambios en la edición para Mac:": {"en": "Changes in the Mac edition:", "de": "Neu in der Mac-Fassung:"},
    "Actualizar desde, para los componentes: {v}": {"en": "Update components from: {v}", "de": "Komponenten aktualisieren von: {v}"},
    "Con las flechas izquierda y derecha eliges de dónde se buscan los componentes: el servidor del juego, GitHub, las dos o una dirección que escribas tú. Son las fuentes del juego original, y solo se instala lo que firma quien lo publica. El juego, en el Mac, se actualiza siempre desde la página de GitHub de esta edición.": {
        "en": "With the left and right arrows you choose where components are looked up: the game server, GitHub, both, or an address you type. These are the original game's sources, and only what its publisher has signed is installed. On the Mac, the game itself is always updated from this edition's GitHub page.",
        "de": "Mit Pfeil links und rechts wählst du, wo Komponenten gesucht werden: beim Server des Spiels, bei GitHub, bei beiden oder bei einer Adresse, die du eingibst. Das sind die Quellen des Originalspiels, und installiert wird nur, was dessen Herausgeber signiert hat. Das Spiel selbst wird auf dem Mac immer von der GitHub-Seite der Mac-Fassung aktualisiert."},
    "No se ha podido abrir. Está en {destino}": {"en": "It could not be opened. It is at {destino}", "de": "Das ließ sich nicht öffnen. Es liegt unter {destino}"},
    "Uno. Abre la página de descargas con la opción de abajo y descarga el archivo ZIP de la última versión: su nombre empieza por PuertoBravo-Mac": {
        "en": "One. Open the downloads page with the option below and download the ZIP file of the latest version: its name starts with PuertoBravo-Mac",
        "de": "Eins. Öffne mit der Option unten die Downloadseite und lade die ZIP-Datei der neuesten Version herunter: Ihr Name beginnt mit PuertoBravo-Mac"},
    "Dos. Cierra el juego": {"en": "Two. Quit the game", "de": "Zwei. Beende das Spiel"},
    "Tres. Abre el ZIP y mueve la aplicación Puerto Bravo que trae a la carpeta Aplicaciones. Cuando el Finder pregunte, elige reemplazar la que hay. No se pierde nada: tus partidas, tus opciones, tu música y tus mods están en otra carpeta": {
        "en": "Three. Open the ZIP and move the Puerto Bravo application inside it to the Applications folder. When the Finder asks, choose to replace the one that is there. Nothing is lost: your saved games, your options, your music and your mods are in another folder",
        "de": "Drei. Öffne die ZIP-Datei und bewege das Programm Puerto Bravo daraus in den Ordner Programme. Wenn der Finder fragt, ersetze das vorhandene. Es geht nichts verloren: Deine Spielstände, deine Optionen, deine Musik und deine Mods liegen in einem anderen Ordner"},
    "Cuatro. Abre el juego. Si macOS no deja abrirlo, ve a Ajustes del Sistema, Privacidad y seguridad, y elige Abrir igualmente. En Opciones, Actualizaciones, la primera línea dice la versión instalada: tiene que ser la nueva": {
        "en": "Four. Open the game. If macOS won't open it, go to System Settings, Privacy & Security, and choose Open Anyway. In Options, Updates, the first line tells you the installed version: it has to be the new one",
        "de": "Vier. Öffne das Spiel. Wenn macOS es nicht öffnen will, geh in die Systemeinstellungen, Datenschutz und Sicherheit, und wähle Dennoch öffnen. In den Optionen unter Aktualisierungen nennt die erste Zeile die installierte Version: Es muss die neue sein"},
    "Se abre en el Finder la carpeta con tus partidas, tus opciones y tus mods.": {
        "en": "The folder with your saved games, your options and your mods opens in the Finder.",
        "de": "Im Finder öffnet sich der Ordner mit deinen Spielständen, deinen Optionen und deinen Mods."},
    "La carpeta con tus partidas, tus opciones y tus mods. Para actualizar no hace falta tocarla.": {
        "en": "The folder with your saved games, your options and your mods. You don't need to touch it to update.",
        "de": "Der Ordner mit deinen Spielständen, deinen Optionen und deinen Mods. Zum Aktualisieren musst du dort nichts ändern."},
}


def en(texto, idioma):
    return texto if idioma == "es" else TEXTOS[texto].get(idioma) or TEXTOS[texto]["en"]


def del_sistema(texto):
    """Para antes de cargar el juego, cuando aún no se sabe en qué idioma va: en el del Mac."""
    from Foundation import NSLocale
    return en(texto, str((NSLocale.preferredLanguages() or ["en"])[0])[:2])


@envuelve("juego.i18n", "cargar")
def cargar(original, idioma=None):
    from juego import i18n
    cod = original(idioma)
    if cod != i18n.ORIGEN:
        i18n._estado["textos"].update({t: en(t, cod) for t in TEXTOS})
    return cod
