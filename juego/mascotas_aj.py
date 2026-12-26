"""Los números y las frases de tus animales: el perro que espera y vigila, el gato, dónde vive cada uno, los perros que
guardan tus sitios, el rastreo de personas y el vecino que los cuida (mascotas_mas.py, mascotas_hogar.py y
perros_guardia.py).

Es la sección mascotas_mas de data/datos/evolucion.json, que un mod puede cambiar y el editor deja editar; lo de aquí es
la copia de serie por si faltan los datos."""
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("mascotas_mas", {
    "enferma_pct": 2, "enferma_vacunado_pct": 0.5, "vacuna_dias": 60, "vacuna_precio": 60, "veterinario_precio": 90, "vigila_metros": 15,
    "gato_precio": 50, "gato_hambre_dia": 40, "gato_animo": 3, "gato_vinculo_caricia": 6, "gato_vinculo_comida": 4,
    # el gato en casa: sus ganas de hacerte caso, los juegos, los trucos y los arañazos (gato_casa.py)
    "gato_raciones_regalo": 2, "gato_ganas_base": 35, "gato_ganas_carino": 0.6, "gato_ganas_hambre": 0.3,
    "gato_juegos_dia": 2, "gato_vinculo_juego": 5, "gato_animo_juego": 2, "gato_juego_minutos": 10,
    "gato_lecciones_dia": 2, "gato_vinculo_leccion": 2, "gato_leccion_minutos": 15, "gato_animo_truco": 2,
    "aranazo_vinculo": 15, "aranazo_pct": 35, "aranazo_salud": 2,
    # dónde vive cada animal y el vecino que los cuida
    "traslado_precio": 15, "vecino_precio": 20, "vecino_vinculo": 2,
    # los perros que guardan tus sitios
    "guarda_base": 30, "guarda_por_proteccion": 5, "guarda_por_adiestra": 0.2, "guarda_por_perro": 10, "guarda_max": 95,
    "guarda_fiero": 1.3, "guarda_ladra": 0.7, "muerde_fuerza": 4, "hiere_pct": 60, "mata_fuerza": 8, "mata_pct": 8, "mata_fiero_pct": 20,
    "herida_min": 5, "herida_max": 25, "salud_guarda": 30, "guardian_hambre_dia": 30, "hambre_max": 85, "guardian_confianza": 60,
    "barrio_por_proteccion": 1.5, "sede_por_proteccion": 3,
    # el rastreo de personas
    "rastreo_metros": 150, "rastreo_fino": 1.5, "rastreo_herido_salud": 40, "rastreo_perdido_metros": 40,
}, {
    "nombres_gato": [tr("Mishi"), tr("Canela"), tr("Tizón"), tr("Luna"), tr("Pelusa"), tr("Garbanzo")],
    "frases_espera": [tr("{perro} se sienta y te espera aquí.")],
    "frases_ven": [tr("{perro} vuelve corriendo a tu lado.")],
    "frases_vigila": [tr("{perro} se tumba junto a tu vehículo. Nadie se acercará.")],
    "frases_enferma": [tr("{perro} está decaído y no come bien: necesita el veterinario de la protectora.")],
    "frases_cura": [tr("El veterinario cura a {perro} y le pone la vacuna. Vuelve a mover el rabo.")],
    "frases_gato_casa": [tr("{gato} sale a recibirte y se te enreda en las piernas.")],
    "frases_gato_esconde": [tr("{gato} no sale a recibirte: lleva días sin que le hagas caso.")],
    "frases_gato_sin_comida": [tr("No te queda comida de gato, y {gato} te mira como si fuera culpa tuya. La venden en la protectora y en las tiendas donde hay pienso de perro.")],
    "frases_gato_sin_hambre": [tr("{gato} huele el plato, te mira y se va: no tiene hambre.")],
    "frases_gato_pasa": [tr("{gato} te mira, bosteza y se va a otro sitio."), tr("{gato} se tumba de espaldas a ti. Hoy no."),
                         tr("{gato} se queda sentad{o}, moviendo solo la punta de la cola. Te ha entendido perfectamente.")],
    "frases_gato_harto": [tr("{gato} ya ha tenido bastantes lecciones por hoy. Mañana más.")],
    "frases_gato_aprende": [tr("¡Se lo sabe! Desde ahora puedes pedirle el truco: {truco}. Si le apetece.")],
    "frases_gato_arana": [tr("{gato} te bufa y te suelta un zarpazo. No es más que un arañazo, pero el mensaje está claro: lleva días sin que le hagas caso.")],
    "frases_gato_bufa": [tr("{gato} te bufa y se aparta. Dale de comer y dale tiempo.")],
    "nombres_vecino": [tr("la señora Remedios, tu vecina"), tr("el señor Tomás, tu vecino"), tr("Nuria, la vecina del tercero"), tr("Julián, el vecino del bajo")],
    "frases_traslado": [tr("{animal} se muda a {casa}. Ahora vive allí.")],
    "frases_traslado_solo": [tr("{animal} vivía en {antes}, que ya no es para ti: l{o} llevas a {casa}, y ahora vive allí.")],
    "frases_sin_casa_gato": [tr("{animal} se queda sin casa tuya donde vivir: l{o} cuidan en la protectora hasta que tengas otra.")],
    "frases_sin_casa_perro": [tr("{animal} se queda sin casa donde esperarte: vuelve contigo.")],
    "frases_sin_sitio": [tr("{animal} ya no tiene nada que guardar en {antes}: espera en la protectora a que le digas adónde va.")],
    "frases_guarda": [tr("{animal} se queda guardando {sitio}.")],
    "frases_guarda_ladra": [tr("Alguien ha intentado entrar en {sitio}. {animal} ha ladrado tanto que ha salido corriendo.")],
    "frases_guarda_muerde": [tr("Alguien ha intentado entrar en {sitio}. {animal} se le ha echado encima y le ha mordido: se ha ido herido.")],
    "frases_guarda_mata": [tr("Alguien ha intentado entrar en {sitio}. {animal} le ha atacado y ya no se ha levantado.")],
    "frases_guarda_falla": [tr("{animal} ha ladrado en {sitio}, pero no ha podido impedir que entraran.")],
    "frases_guarda_herido": [tr("{animal} ha salido herid{o} de la pelea: lléval{o} al veterinario de la protectora.")],
    "frases_guarda_muere": [tr("{animal} no ha sobrevivido a la pelea defendiendo {sitio}.")],
    "frases_barrio_aviso": [tr("{animal}, que guarda {sitio}, no para de ladrar: tu gente sabe que vienen.")],
    "frases_guardian_hambre": [tr("{animal}, que guarda {sitio}, lleva sin comer: necesita que alguien le dé de comer.")],
    "frases_rastreo": [tr("{perro} pega el hocico al suelo y tira de ti: {quien}, {donde}. Te marca el camino.")],
    "frases_rastreo_nada": [tr("{perro} olfatea a un lado y a otro, pero no encuentra rastro de nadie a quien buscar.")],
    "frases_vecino": [tr("{vecino} se ocupará de tus animales: comida, agua y un paseo cada día, también si estás fuera o en prisión.")],
    "frases_vecino_deja": [tr("{vecino} deja de cuidar a tus animales: no le ha llegado el pago de hoy.")],
    "frases_vecino_enfermo": [tr("{vecino} te escribe: {animal} está mal. Habría que llevarl{o} al veterinario de la protectora.")],
}, cero=("enferma_pct", "enferma_vacunado_pct", "gato_animo", "gato_raciones_regalo", "gato_ganas_base", "gato_ganas_carino", "gato_ganas_hambre", "gato_juegos_dia", "gato_vinculo_juego",
         "gato_animo_juego", "gato_juego_minutos", "gato_lecciones_dia", "gato_vinculo_leccion", "gato_leccion_minutos", "gato_animo_truco", "aranazo_vinculo",
         "aranazo_pct", "aranazo_salud", "traslado_precio", "vecino_precio", "vecino_vinculo", "guarda_base", "guarda_por_proteccion",
         "guarda_por_adiestra", "guarda_por_perro", "hiere_pct", "mata_pct", "mata_fiero_pct", "herida_min", "herida_max", "salud_guarda", "guardian_hambre_dia",
         "barrio_por_proteccion", "sede_por_proteccion"))
