/* El programa de «Puerto Bravo.app»: arranca el Python que va dentro de la aplicación y, con él, macos/__main__.py.
 *
 * Hace falta un programa propio para que macOS y VoiceOver llamen al juego por su nombre y no «python». Con -I delante hace
 * de Python a secas: así llama el port a sus procesos auxiliares (macos/ia_local.py). Lo compila macos/compilar.py.
 */
#include <Python.h>
#include <libgen.h>
#include <limits.h>
#include <mach-o/dyld.h>

int main(int argc, char **argv) {
    char aqui[PATH_MAX], programa[PATH_MAX], contents[PATH_MAX], ruta[PATH_MAX];
    uint32_t n = sizeof aqui;
    if (_NSGetExecutablePath(aqui, &n) != 0 || realpath(aqui, programa) == NULL)
        return 1;
    /* .../Puerto Bravo.app/Contents/MacOS/Puerto Bravo: se quitan los dos últimos trozos. */
    if (dirname_r(programa, aqui) == NULL || dirname_r(aqui, contents) == NULL)
        return 1;

    int de_python = argc > 1 && strcmp(argv[1], "-I") == 0;
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);           /* nada de fuera: ni variables PYTHON... ni paquetes del usuario */
    config.parse_argv = de_python;
    config.optimization_level = 1;                  /* como el juego compilado de Windows (setup_cx.py) */
    config.write_bytecode = 0;                      /* la aplicación no escribe nunca dentro de sí misma: rompería su firma */

    PyStatus estado = PyConfig_SetBytesArgv(&config, argc, argv);
    if (!PyStatus_Exception(estado))
        estado = PyConfig_SetBytesString(&config, &config.executable, programa);
    if (!PyStatus_Exception(estado)) {
        snprintf(ruta, sizeof ruta, "%s/Resources/python", contents);
        estado = PyConfig_SetBytesString(&config, &config.home, ruta);
    }
    if (!PyStatus_Exception(estado) && !de_python) {
        snprintf(ruta, sizeof ruta, "%s/Resources/programa/macos/__main__.py", contents);
        estado = PyConfig_SetBytesString(&config, &config.run_filename, ruta);
    }
    if (!PyStatus_Exception(estado))
        estado = Py_InitializeFromConfig(&config);
    PyConfig_Clear(&config);
    if (PyStatus_Exception(estado))
        Py_ExitStatusException(estado);
    if (!de_python)
        PySys_SetObject("frozen", Py_True);         /* para el juego, esto es el juego compilado */
    return Py_RunMain();
}
