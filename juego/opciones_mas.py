"""Las opciones de las mecánicas que se suman a una sección ya existente de Opciones, sin tocar menus_opciones.py, que ya
no cabe más.

Cada módulo da las suyas con opciones(si_no, lista_p, D), como los del campo (opciones_campo.py), y se apunta en la lista
de su sección. Salen al final de ella, en el orden en que se leen aquí."""
from . import oficios_oido, abuelos_cuidan, acciones_lugar, alarma_golpes, ampliar_negocios, armas_en_casa, aparcado, asaltos, aspecto_vehiculos, ataudes_distancia, cabina_pintura, cuenta_negocio, encargos_taller, gasolinera_propia, genero_piezas, pagar_de, avisar, aviso_pendientes, avisos_voz, calabozo, captura, turno_comisaria, cara_tapada, carretera_entorno, casa_limpia, cesta_ropa, cielo_ambiente, coche_pareja, cocina_pasos, cocina_raciones, dinero_movimientos, distancias, encargos_red, familia_tope, ferrocarril_sucesos, fijar_filtro, fin_cita, gente_conocida, grupo_golpes, helicoptero_ataque, herencia_eleccion, huida_agua, localidades_mods, llevar_conocido, locales_perdidos, mascaras, movil_apartados, negocios_mas, nietos, ninera_fija, nombres_gente, pareja_dia, patio_casa, perfil_juego, policia_mapa, por_contestar, prision_fuera, puerta_sucio, recuperar_regalo, sucesos_fases, turnos_hosteleria, vacaciones, vehiculo_puerta, viaje_gps, rodeos, ventanilla_comida, viaje_familia, vida_en_casa, cursos
from .i18n import tr


def _por_seccion():
    """{título de la sección: módulos}. Los títulos son los mismos textos con que menus_opciones.py abre cada una."""
    return {
        tr("Voz"): (avisos_voz,),
        tr("Movimiento y conducción"): (carretera_entorno, ferrocarril_sucesos, vehiculo_puerta, aparcado, viaje_gps, rodeos),
        tr("Orientación y avisos"): (distancias, aspecto_vehiculos),
        tr("Combate y dificultad"): (fijar_filtro,),
        tr("La calle: gente, policía y bandas"): (nombres_gente, gente_conocida, aviso_pendientes, calabozo, turno_comisaria, helicoptero_ataque, policia_mapa, cielo_ambiente, alarma_golpes, huida_agua, asaltos, mascaras, cara_tapada, captura),
        tr("Tu banda, tu armero y tu taller de armas"): (grupo_golpes, locales_perdidos),
        tr("Vida, reputación y consecuencias"): (perfil_juego, dinero_movimientos, sucesos_fases, acciones_lugar, cesta_ropa, puerta_sucio, casa_limpia, patio_casa, cocina_pasos, cocina_raciones, turnos_hosteleria, oficios_oido, ventanilla_comida, coche_pareja, llevar_conocido, recuperar_regalo, vida_en_casa, armas_en_casa, pareja_dia, fin_cita, prision_fuera, vacaciones, cursos, viaje_familia, negocios_mas,
                                                 cuenta_negocio, ampliar_negocios, pagar_de, gasolinera_propia, encargos_taller, cabina_pintura, genero_piezas, ataudes_distancia,
                                                  familia_tope, ninera_fija, nietos, abuelos_cuidan, herencia_eleccion),
        tr("El móvil y el portátil"): (avisar, por_contestar, movil_apartados),
        tr("Jugar en línea"): (encargos_red,),
        tr("Partidas guardadas"): (localidades_mods,),
    }


def extra(titulo, si_no, lista_p, D):
    """Las opciones que se suman a la sección de ese título."""
    ops = []
    for modulo in _por_seccion().get(titulo, ()):
        ops += modulo.opciones(si_no, lista_p, D)
    return ops
