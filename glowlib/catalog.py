"""Animations, palettes and styles: names and texts the app and the settings share."""

# The order is the shader's MODE number: shaders/glow_<index>.frag.qsb
MODES = ("rainbow", "comet", "twin", "breathe", "drop", "stage", "arena",
         "scanner", "eq", "rain", "fire", "storm", "siren", "aurora")

MODE_TEXT = {
    "rainbow": ("Arcoíris", "El espectro recorre el borde"),
    "comet": ("Cometa", "Una cabeza brillante y su estela"),
    "twin": ("Gemelos", "Dos destellos opuestos"),
    "breathe": ("Respiración", "Tres ondas suaves"),
    "drop": ("Drop", "Láseres de festival"),
    "stage": ("Escenario", "Cada golpe nace donde suena"),
    "arena": ("Arena", "Cada monitor es un parlante"),
    "scanner": ("Escáner", "Barre de monitor a monitor"),
    "eq": ("Ecualizador", "Barras en el borde inferior"),
    "rain": ("Lluvia", "Gotas que salpican abajo"),
    "fire": ("Fuego", "Llamas desde abajo"),
    "storm": ("Tormenta", "Relámpagos en cada golpe"),
    "siren": ("Sirena", "Luces que alternan"),
    "aurora": ("Aurora", "Cortinas tranquilas"),
}

PALETTES = {
    "Neón": ["#ff2bd6", "#00f0ff", "#7a2bff"],
    "Aurora": ["#00ffa3", "#00b3ff", "#8a5cff"],
    "Atardecer": ["#ff5f6d", "#ffc371", "#ff2e97"],
    "Océano": ["#00c6ff", "#0072ff", "#00ffd5"],
    "Fuego": ["#ff2a00", "#ff8a00", "#ffd000"],
    "Hielo": ["#e0f7ff", "#7dd3fc", "#a78bfa"],
    "Rave": ["#00f0ff", "#b000ff", "#ff0080"],
    "Main Stage": ["#00e5ff", "#2962ff", "#d500f9", "#ff1744", "#ffd600"],
    "Arena": ["#00e5ff", "#ff00aa", "#7c00ff", "#ffb300"],
    "Policía": ["#ff1744", "#2962ff"],
    "Tormenta": ["#1a237e", "#7c4dff", "#e0f7ff"],
    "Boreal": ["#00ff9d", "#00e5ff", "#b388ff"],
}


def _palette(name, modes, **values):
    return {"COLOUR_MODE": "palette", "PALETTE": PALETTES[name], "MODES_ON": modes, **values}


# name, description, group (calma: para trabajar, musica, escena), values over the defaults
STYLES = [
    ("Siri", "El original", "calma", {}),
    ("Neón", "Vivo y nítido", "calma", _palette("Neón", ["comet", "twin"], SPEED=1.4, PEAK_ALPHA=1.0,
                                                THICKNESS=70, FALLOFF=3.2)),
    ("Aurora", "Lento y envolvente", "calma", _palette("Aurora", ["rainbow", "breathe"], SPEED=0.6, PEAK_ALPHA=0.8,
                                                       THICKNESS=130, FALLOFF=1.8, SURGE_THICKNESS=180)),
    ("Fuego", "Cálido e intenso", "calma", _palette("Fuego", ["comet", "twin"], SPEED=1.2, PEAK_ALPHA=0.9,
                                                    THICKNESS=100, FALLOFF=2.2)),
    ("Minimal", "Blanco y discreto", "calma", {"COLOUR_MODE": "single", "PALETTE": ["#ffffff"],
                                              "MODES_ON": ["breathe"], "SPEED": 0.8, "PEAK_ALPHA": 0.45,
                                              "THICKNESS": 50, "FALLOFF": 3.0, "WHITE_HOT": 0.2}),
    ("Boreal", "Cortinas suaves para trabajar", "calma", _palette("Boreal", ["aurora"], SPEED=0.8, PEAK_ALPHA=0.7,
                                                                  THICKNESS=120, FALLOFF=1.8)),
    ("Fiesta", "Máxima reacción a la música", "musica", {"SATURATION": 1.0, "SPEED": 1.6, "PEAK_ALPHA": 1.0,
                                                         "THICKNESS": 80, "FALLOFF": 2.2, "SURGE_THICKNESS": 200,
                                                         "WHITE_HOT": 0.8, "BEAT_FLOOR": 0.15}),
    ("Drop", "Láseres que saltan en cada golpe", "musica", _palette("Rave", ["drop"], SPEED=1.3, PEAK_ALPHA=1.0,
                                                                    THICKNESS=60, FALLOFF=3.5, SURGE_THICKNESS=220,
                                                                    WHITE_HOT=0.9, BEAT_FLOOR=0.08)),
    ("Festival en vivo", "Colores del show que ves", "musica", {"COLOUR_MODE": "screen", "MODES_ON": ["stage", "drop"],
                                                               "PEAK_ALPHA": 1.0, "THICKNESS": 70, "FALLOFF": 2.8,
                                                               "SURGE_THICKNESS": 220, "WHITE_HOT": 0.75}),
    ("Main Stage", "Escenario de festival", "musica", _palette("Main Stage", ["stage"], PEAK_ALPHA=1.0, THICKNESS=70,
                                                               FALLOFF=2.8, SURGE_THICKNESS=200, WHITE_HOT=0.6)),
    ("Arena", "Láseres y golpes en estéreo", "musica", _palette("Arena", ["arena"], PEAK_ALPHA=1.0, THICKNESS=60,
                                                                SURGE_THICKNESS=240, WHITE_HOT=0.85, STEREO=1.0)),
    ("Ecualizador", "Barras al ritmo abajo", "musica", {"MODES_ON": ["eq"], "SATURATION": 1.0, "PEAK_ALPHA": 1.0,
                                                        "THICKNESS": 80, "SURGE_THICKNESS": 200}),
    ("KITT", "Escáner rojo", "escena", {"MODES_ON": ["scanner"], "SATURATION": 1.0, "PEAK_ALPHA": 1.0,
                                        "THICKNESS": 60, "FALLOFF": 3.0}),
    ("Lluvia", "Gotas por los costados", "escena", _palette("Océano", ["rain"], PEAK_ALPHA=0.9, THICKNESS=60,
                                                            FALLOFF=2.8)),
    ("Fogata", "Llamas que suben", "escena", _palette("Fuego", ["fire"], PEAK_ALPHA=1.0, THICKNESS=90, FALLOFF=2.0,
                                                      WHITE_HOT=0.5)),
    ("Tormenta", "Relámpagos en cada golpe", "escena", _palette("Tormenta", ["storm"], PEAK_ALPHA=1.0, THICKNESS=70,
                                                                FALLOFF=2.6, WHITE_HOT=0.9, SURGE_THICKNESS=220)),
    ("Patrulla", "Luces de policía", "escena", _palette("Policía", ["siren"], PEAK_ALPHA=1.0, THICKNESS=60,
                                                        FALLOFF=3.0)),
]

# sliders: label, hint, how the value reads (see GlowSlider.qml). Range and step from
# config.LIMITS and STEPS.
FIELDS = {
    "SPEED": ("Velocidad", "", "x2"),
    "PEAK_ALPHA": ("Intensidad", "Opacidad junto al borde", "%"),
    "THICKNESS": ("Grosor", "Cuánto entra la luz en la pantalla", "px"),
    "FALLOFF": ("Concentración", "Alto: pegado al borde. Bajo: más difuso", "f1"),
    "FADE_SECONDS": ("Fundido", "Tiempo para aparecer y desaparecer", "s2"),
    "SATURATION": ("Saturación", "De tonos pastel a colores intensos", "%"),
    "SCREEN_FLASH": ("Destellos del video", "Los flashes de la imagen encienden el borde", "%"),
    "STEREO": ("Separación estéreo",
               "En 0 todas las pantallas reaccionan igual. Al máximo, cada lado sigue solo su canal", "%"),
    "SURGE_THICKNESS": ("Profundidad del golpe", "Hasta dónde empujan los graves", "px"),
    "WHITE_HOT": ("Núcleo blanco", "Cuánto se blanquea el borde con los graves", "%"),
    "BEAT_FLOOR": ("Brillo entre golpes", "Qué tan tenue queda entre uno y otro", "%"),
    "KICK_JUMP": ("Latigazo", "Salto del patrón en cada golpe", "pct1"),
    "BEAT_SPEED": ("Aceleración en el golpe", "Impulso extra de velocidad", "x1"),
    "TREBLE_SPEED": ("Brillo de agudos", "Los platillos aceleran el patrón", "x1"),
    "BEAT_SENSITIVITY": ("Exigencia del golpe", "Alto: solo cuentan los golpes fuertes", "x1"),
    "BEAT_DECAY": ("Caída del golpe", "Qué tan rápido se apaga", "per_s"),
    "ATTACK": ("Ataque", "Tiempo para subir", "ms"),
    "RELEASE": ("Liberación", "Tiempo para bajar", "ms"),
    "MUSIC_RMS_ON": ("Umbral de sonido", "Volumen mínimo que cuenta como música", "f3"),
    "MUSIC_HOLD": ("Espera tras el silencio", "Cuánto sigue encendido cuando la música para", "s1"),
}
STEPS = {"SPEED": 0.05, "PEAK_ALPHA": 0.01, "THICKNESS": 1, "FALLOFF": 0.1, "FADE_SECONDS": 0.05,
         "SATURATION": 0.01, "SCREEN_FLASH": 0.01, "STEREO": 0.01, "SURGE_THICKNESS": 1, "WHITE_HOT": 0.01,
         "BEAT_FLOOR": 0.01, "KICK_JUMP": 0.005, "BEAT_SPEED": 0.1, "TREBLE_SPEED": 0.1, "BEAT_SENSITIVITY": 0.1,
         "BEAT_DECAY": 0.5, "ATTACK": 0.002, "RELEASE": 0.01, "MUSIC_RMS_ON": 0.001, "MUSIC_HOLD": 0.5}

# the tab underline and slider fill for "spectrum", which has no palette of its own
SPECTRUM = ["#ff5a5a", "#ffc83d", "#3ddc84", "#2bb8ff", "#a05cff"]
