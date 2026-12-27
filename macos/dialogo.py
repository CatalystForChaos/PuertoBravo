"""Los cuadros del sistema: el de escribir, que el juego abre con F2 en cualquier cuadro de texto, y los avisos.

El de escribir es un campo de texto de macOS de verdad: VoiceOver lo lee letra a letra y admite dictado, pegar y cualquier
método de entrada."""
from .enganche import sustituye


def _alerta(titulo, texto=""):
    import AppKit as ak
    app = ak.NSApplication.sharedApplication()
    app.setActivationPolicy_(ak.NSApplicationActivationPolicyRegular)       # sin esto, antes de abrir el juego, el cuadro no recibe el teclado
    app.activateIgnoringOtherApps_(True)
    alerta = ak.NSAlert.alloc().init()
    alerta.setMessageText_(titulo)
    alerta.setInformativeText_(texto)
    return alerta


def avisar(titulo, texto):
    _alerta(titulo, texto).runModal()


@sustituye("juego.cuadro_windows", "disponible")
def disponible():
    return True


@sustituye("juego.cuadro_windows", "pedir")
def pedir(titulo, inicial="", maximo=120, secreto=False, ventana=None):
    """Abre el cuadro y devuelve lo escrito, o None si se cancela o no se puede abrir."""
    from juego import registro
    from juego.i18n import tr
    try:
        import AppKit as ak
        alerta = _alerta(titulo)
        alerta.addButtonWithTitle_(tr("Aceptar"))
        alerta.addButtonWithTitle_(tr("Cancelar")).setKeyEquivalent_("\x1b")            # Escape
        campo = (ak.NSSecureTextField if secreto else ak.NSTextField).alloc().initWithFrame_(((0, 0), (420, 24)))
        campo.setStringValue_(str(inicial or ""))
        campo.setAccessibilityLabel_(titulo)
        alerta.setAccessoryView_(campo)
        alerta.window().setInitialFirstResponder_(campo)
        if alerta.runModal() != ak.NSAlertFirstButtonReturn:
            return None
        return str(campo.stringValue()).replace("\r\n", " ").replace("\n", " ")[:maximo]
    except Exception:                                   # frontera con macOS: si falla, se sigue escribiendo en el cuadro del juego
        registro.excepcion("cuadro_windows", "No se ha podido abrir el cuadro de texto de macOS")
        return None
