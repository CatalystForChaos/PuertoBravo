# Puerto Bravo für den Mac, for the Mac, para Mac

[Deutsch](#deutsch), [English](#english), [Español](#español)

## Deutsch

Inoffizielle Mac-Fassung des Audiospiels [Puerto Bravo: Ley del Asfalto](https://github.com/hxebolax/PuertoBravo) von Héctor J. Benítez Corredera (hxebolax) und allen, die daran mitarbeiten. Das Spiel selbst ist unverändert. Neu sind nur die Teile, die es auf dem Mac zum Laufen bringen, im Ordner `macos`.

Voraussetzungen: ein Mac mit Apple Chip, also M1 oder neuer, ab macOS 14, und etwa 3 Gigabyte freier Platz.

### Installieren

1. Auf der [Seite der neuesten Version](https://github.com/CatalystForChaos/PuertoBravo/releases/latest) unter Assets die Datei herunterladen, deren Name mit `PuertoBravo-Mac` beginnt. Die anderen Dateien braucht nur das Spiel selbst.
2. Die ZIP-Datei öffnen und das Programm Puerto Bravo in den Ordner Programme bewegen.
3. Puerto Bravo öffnen. macOS lehnt das beim ersten Mal ab, weil das Programm nicht bei Apple angemeldet ist. Dann in den Systemeinstellungen unter Datenschutz und Sicherheit die Taste „Dennoch öffnen“ drücken. Das ist nur einmal nötig.

### Aktualisieren

Das Spiel meldet neue Versionen beim Start und installiert sie auf Wunsch selbst: Optionen, Aktualisierungen. Sie kommen von dieser Seite. Sprachen, Stimmen, Geräusche und Mods, die das Spiel Komponenten nennt, kommen weiterhin direkt vom Originalprojekt.

Spielstände, Optionen, Mods und eigene Musik liegen nicht im Programm, sondern im Benutzerordner unter `Library/Application Support/Puerto Bravo`. Sie bleiben erhalten, wenn das Programm ersetzt wird.

### Tasten auf dem Mac

- Die Schnellnavigation mit Pfeiltasten von VoiceOver muss aus sein, sonst kommen die Pfeiltasten nicht im Spiel an. VoiceOver-Tasten mit Umschalt Q schalten sie um.
- Die Befehlstaste wirkt überall wie Control. Das ist wichtig beim Schießen: Control mit einer Pfeiltaste wechselt auf dem Mac den Schreibtisch.
- Die Wahltaste mit einer F-Taste wirkt wie Control mit dieser F-Taste, außer bei F4. Einige dieser Control-Kombinationen belegt macOS selbst.
- Bild auf und Bild ab sind Fn mit Pfeil auf und Pfeil ab. Bei vielen Tastaturen brauchen auch die F-Tasten Fn.
- F2 öffnet in jedem Textfeld des Spiels ein Eingabefeld von macOS.
- Befehlstaste Q beendet das Spiel.

### Fehler melden

Bitte [hier](https://github.com/CatalystForChaos/PuertoBravo/issues) und nicht beim Originalprojekt. Dessen Entwickler betreut nur die Windows-Fassung.

### Aus dem Quellcode starten

Das geht auch auf einem Mac mit Intel-Prozessor, ist dort aber nicht geprüft. Dieses Repository laden, Zweig `macos`, im Terminal in den Ordner wechseln, `macos/preparar.sh` ausführen und danach `jugar.command` öffnen. So gestartet, aktualisiert sich das Spiel nicht selbst.

## English

Unofficial Mac edition of the audio game [Puerto Bravo: Ley del Asfalto](https://github.com/hxebolax/PuertoBravo) by Héctor J. Benítez Corredera (hxebolax) and its contributors. The game itself is unchanged. Only the parts that make it run on a Mac are new, in the `macos` folder.

Requirements: a Mac with Apple silicon, that is, M1 or later, macOS 14 or later, and about 3 gigabytes of free space.

### Installing

1. On the [latest version's page](https://github.com/CatalystForChaos/PuertoBravo/releases/latest), under Assets, download the file whose name starts with `PuertoBravo-Mac`. Only the game itself needs the other files.
2. Open the ZIP file and move the Puerto Bravo application to the Applications folder.
3. Open Puerto Bravo. The first time, macOS refuses, because the application is not registered with Apple. Then go to System Settings, Privacy & Security, and press the Open Anyway button. You only need to do this once.

### Updating

The game announces new versions when it starts and installs them itself if you ask it to: Options, Updates. They come from this page. Languages, voices, sounds and mods, which the game calls components, still come straight from the original project.

Saved games, options, mods and your own music are not inside the application but in your home folder, under `Library/Application Support/Puerto Bravo`. They are kept when the application is replaced.

### Keys on the Mac

- Turn off VoiceOver's arrow-key Quick Nav, or the arrow keys will not reach the game. The VoiceOver keys with Shift Q toggle it.
- Command works as Control everywhere. This matters when shooting: Control with an arrow key switches desktops on a Mac.
- Option with an F key works as Control with that F key, except F4. macOS keeps some of those Control combinations for itself.
- Page Up and Page Down are Fn with the up and down arrows. On many keyboards the F keys need Fn too.
- F2 opens a macOS text field in any of the game's text prompts.
- Command Q quits the game.

### Reporting problems

Please report them [here](https://github.com/CatalystForChaos/PuertoBravo/issues), not to the original project. Its developer only looks after the Windows edition.

### Running from source

This also works on a Mac with an Intel processor, though it has not been tested there. Get this repository, branch `macos`, go to the folder in Terminal, run `macos/preparar.sh` and then open `jugar.command`. Started this way, the game does not update itself.

## Español

Edición no oficial para Mac del audiojuego [Puerto Bravo: Ley del Asfalto](https://github.com/hxebolax/PuertoBravo), de Héctor J. Benítez Corredera (hxebolax) y quienes han colaborado. El juego es el mismo. Solo es nuevo lo que hace falta para que funcione en el Mac, en la carpeta `macos`.

Hace falta un Mac con chip de Apple, es decir, M1 o posterior, con macOS 14 o posterior y unos 3 gigas libres.

### Instalar

1. En la [página de la última versión](https://github.com/CatalystForChaos/PuertoBravo/releases/latest), en Assets, baja el archivo cuyo nombre empieza por `PuertoBravo-Mac`. Los demás solo los necesita el propio juego.
2. Abre el ZIP y mueve la aplicación Puerto Bravo a la carpeta Aplicaciones.
3. Abre Puerto Bravo. La primera vez macOS no deja, porque la aplicación no está registrada en Apple. Ve entonces a Ajustes del Sistema, Privacidad y seguridad, y pulsa el botón Abrir igualmente. Solo hay que hacerlo una vez.

### Actualizar

El juego avisa de las versiones nuevas al abrirse y las instala él mismo si se lo pides: Opciones, Actualizaciones. Salen de esta página. Los idiomas, las voces, los sonidos y los mods, que el juego llama componentes, siguen viniendo directamente del proyecto original.

Las partidas, las opciones, los mods y tu música no están dentro de la aplicación, sino en tu carpeta personal, en `Library/Application Support/Puerto Bravo`. Se conservan al cambiar la aplicación por otra.

### Teclas en el Mac

- La navegación rápida con flechas de VoiceOver tiene que estar apagada, o las flechas no llegan al juego. Las teclas de VoiceOver con Mayúsculas Q la encienden y la apagan.
- Comando vale como Control en todo el juego. Importa al disparar: en el Mac, Control con una flecha cambia de escritorio.
- Opción con una tecla F vale como Control con esa tecla F, menos con F4. macOS se queda con algunas de esas combinaciones de Control.
- Re Pág y Av Pág son Fn con las flechas arriba y abajo. En muchos teclados, las teclas F también necesitan Fn.
- F2 abre un campo de texto de macOS en cualquier cuadro de texto del juego.
- Comando Q sale del juego.

### Avisar de un fallo

[Aquí](https://github.com/CatalystForChaos/PuertoBravo/issues), y no en el proyecto original: su autor solo lleva la edición de Windows.

### Jugar desde el código fuente

También vale para un Mac con procesador de Intel, aunque ahí no está probado. Baja este repositorio, rama `macos`, entra en la carpeta en Terminal, ejecuta `macos/preparar.sh` y abre `jugar.command`. Así el juego no se actualiza solo.

## Lizenz, license, licencia

[CC BY-NC 4.0](../LICENSE), wie das Original, same as the original, como el original. Die Idee für die VoiceOver-Ansagen stammt aus der Mac-Fassung von [Urh2006](https://github.com/Urh2006/PuertoBravo). The idea for the VoiceOver announcements comes from Urh2006's Mac edition. La idea de los anuncios de VoiceOver viene de la edición para Mac de Urh2006.
