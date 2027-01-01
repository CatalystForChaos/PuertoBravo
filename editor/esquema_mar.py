"""Esquema del editor para el mar (data/datos/mar_abierto.json): lo que se dice de lo que pescas (juego/pesca_capturas.py).
También, los kilos y los centímetros de cada pez."""
from juego.i18n import tr
from juego import pesca_capturas
from .esquema_policia_equipo import _campos_de, c

_G_PIEZA = tr("Cómo sale cada pieza")
_G_PIZARRA = tr("La pizarra de la lonja")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_CAPTURAS = {
    "suerte_min": (tr("El más pequeño: por cuánto se multiplica su valor"), _G_PIEZA, tr("Es también el que menos pesa de su especie."), 0.1, 10),
    "suerte_max": (tr("El más grande: por cuánto se multiplica su valor"), _G_PIEZA, tr("Es también el que más pesa de su especie."), 0.1, 10),
    "marca_min": (tr("El récord de la lonja: lo más fácil de batir"), _G_PIZARRA, tr("Entre 0, el más pequeño de la especie, y 1, el más grande. Cada partida sortea el suyo."), 0, 1),
    "marca_max": (tr("El récord de la lonja: lo más difícil de batir"), _G_PIZARRA, tr("Entre 0 y 1."), 0, 1),
    "premio_veces": (tr("El premio: veces el valor de la pieza"), _G_PIZARRA, "", 0, 100),
    "premio_min": (tr("El premio más pequeño"), _G_PIZARRA, tr("En euros."), 0, 100000),
    "premio_prestigio": (tr("El prestigio que da"), _G_PIZARRA, "", 0, 100),
}
_ET_CAPTURAS = {"frases_pican": tr("Cuando pican"), "frases_primera": tr("La primera de su especie"), "frases_record": tr("Bates tu récord"), "frases_pizarra": tr("Bates el récord de la lonja")}

CAMPOS_PEZ = [
    c("kg_min", tr("Kilos que pesa el más pequeño"), "decimal", tr("Con 0, al pescarlo no se dice lo que pesa."), minimo=0, maximo=10000),
    c("kg_max", tr("Kilos que pesa el más grande"), "decimal", "", minimo=0, maximo=10000),
    c("cm_min", tr("Centímetros que mide el más pequeño"), "decimal", tr("Con 0, no se dice lo que mide."), minimo=0, maximo=10000),
    c("cm_max", tr("Centímetros que mide el más grande"), "decimal", "", minimo=0, maximo=10000),
]

ESQUEMAS = {
    "ajuste_pesca_capturas": {"titulo": tr("Lo que pescas: récords y lo que se dice"), "resumen": lambda d: tr("Premio de la pizarra: {n} veces el valor").format(n=d.get("premio_veces", 1.5)),
                              "campos": _campos_de(pesca_capturas.AJ, _CAPTURAS, ("suerte_min", "suerte_max", "marca_min", "marca_max", "premio_veces", "premio_prestigio"),
                                                   {"duenos": (tr("Quién puede tener un récord en la lonja"), tr("Uno por línea, con su artículo."))},
                                                   {"frases_pizarra": "{quien}, {kilos}, {euros}"}, _ET_CAPTURAS)},
}
SECCIONES = [("pesca_capturas", tr("Lo que pescas: récords y lo que se dice"), "ajuste_pesca_capturas")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    for campo in CAMPOS_PEZ:
        if not any(cp["k"] == campo["k"] for cp in esquemas["pez"]["campos"]):
            esquemas["pez"]["campos"].append(dict(campo))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "basuras"), len(secciones) - 1) + 1
    secciones[pos:pos] = [x for x in SECCIONES if not any(s[0] == x[0] for s in secciones)]
