#version 440
// Compilar una variante por animación (MODE de 0 a 13):
//   pyside6-qsb --qt6 -D MODE=5 -o glow_5.frag.qsb glow.frag
// Cada uniforme se llama igual que una propiedad de GlowLayer.qml.
// ShaderEffect no admite arrays: por eso c0..c5 y p0..p7 van sueltos.
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;       // obligatorio, offset 0
    float qt_Opacity;     // obligatorio, offset 64
    vec4 view;
    vec4 monitor;
    vec4 desk;
    vec4 c0;
    vec4 c1;
    vec4 c2;
    vec4 c3;
    vec4 c4;
    vec4 c5;
    vec4 p0;
    vec4 p1;
    vec4 p2;
    vec4 p3;
    vec4 p4;
    vec4 p5;
    vec4 p6;
    vec4 p7;
    vec4 bandsL;
    vec4 bandsR;
    float monitorIndex;
    float monitorCount;
    float monitorPan;
    float paletteCount;
    float spectrum;
    float saturation;
    float time;
    float travel;
    float sweep;
    float siren;
    float thickness;
    float surgeThickness;
    float falloff;
    float peak;
    float whiteHot;
    float beatFloor;
    float beatDecay;
    float stereo;
    float music;
    float bars;
    float glowOpacity;
};

// ===== GLOW CORE =====  (idéntico en el prototipo WebGL y en Qt; no dividir)
// MODE (0..13) se define al compilar: un programa pequeño por animación.
// Varias animaciones a la vez = varias capas apiladas con mezcla normal.
// Regla de oro: todo es función continua de la posición. Nada de índices,
// tablas, booleanos por borde ni números aleatorios por muestra.
const float PI = 3.14159265;

float sat(float v) { return clamp(v, 0.0, 1.0); }
float ringDist(float a) { a = fract(a); return min(a, 1.0 - a); }
float bell(float v) { return exp(-v * v); }
float hash1(float n) { return fract(sin(n * 127.1 + 311.7) * 43758.5453); }

// ruido suave 0..1 (senos desfasados): nunca produce escalones
float drift(float v, float t, float scale, float seed) {
    float s = sin(2.0 * PI * (v * scale + t * 0.13) + seed)
            + sin(2.0 * PI * (v * scale * 2.3 - t * 0.21) + 1.7 + seed) / 2.3
            + sin(2.0 * PI * (v * scale * 4.1 + t * 0.37) + 4.2 + seed) / 4.1
            + sin(2.0 * PI * (v * scale * 7.7 - t * 0.55) + 2.9 + seed) / 7.7;
    return sat(0.5 + 0.43 * s);
}

vec3 hsv(float h, float s) {
    vec3 k = abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0);
    return mix(vec3(1.0), clamp(k - 1.0, 0.0, 1.0), s);
}

vec3 stopAt(int i) {
    if (i == 0) return c0.rgb;
    if (i == 1) return c1.rgb;
    if (i == 2) return c2.rgb;
    if (i == 3) return c3.rgb;
    if (i == 4) return c4.rgb;
    return c5.rgb;
}

vec4 pulseAt(int i) {   // x = paneo 0..1, y = edad en s, z = fuerza, w = tono
    if (i == 0) return p0;
    if (i == 1) return p1;
    if (i == 2) return p2;
    if (i == 3) return p3;
    if (i == 4) return p4;
    if (i == 5) return p5;
    if (i == 6) return p6;
    return p7;
}

// paleta mezclada en luz lineal: sin zonas grises entre dos colores vivos
vec3 palette(float tone, bool cyclic) {
    int n = int(paletteCount + 0.5);
    if (n <= 1) return c0.rgb;
    int segments = cyclic ? n : n - 1;
    float pos = (cyclic ? fract(tone) : sat(tone)) * float(segments);
    int i = min(int(pos), segments - 1);
    int j = i + 1 == n ? 0 : i + 1;
    vec3 a = stopAt(i), b = stopAt(j);
    return sqrt(mix(a * a, b * b, smoothstep(0.0, 1.0, pos - float(i))));
}

vec3 tint(int mode, float tone) {
    if (spectrum < 0.5) return palette(tone, mode == 0);
    vec3 k = vec3(0.0, 1.0, 1.0);                       // tono base, recorrido, saturación
    if (mode == 1) k = vec3(0.56, 0.30, 1.0);
    if (mode == 2) k = vec3(0.80, 0.225, 1.0);
    if (mode == 3) k = vec3(0.62, 0.10, 0.875);
    if (mode == 4) k = vec3(0.50, 0.33, 1.0);
    if (mode == 5) k = vec3(0.50, 0.40, 1.0);
    if (mode == 6) k = vec3(0.55, 0.45, 1.0);
    if (mode == 7) k = vec3(0.98, 0.06, 1.0);
    if (mode == 8) k = vec3(0.33, -0.33, 1.0);
    if (mode == 9) k = vec3(0.55, 0.12, 1.0);
    if (mode == 10) k = vec3(0.00, 0.13, 1.0);
    if (mode == 11) k = vec3(0.62, 0.12, 0.8);
    if (mode == 12) k = vec3(0.00, 0.64, 1.0);
    if (mode == 13) k = vec3(0.38, 0.45, 0.9);
    return hsv(k.x + k.y * tone, saturation * k.z);
}

// ---- estéreo: el sonido es un campo continuo a lo ancho del escritorio ----
float side(float X) { return smoothstep(0.0, 1.0, X); }
vec3 soundAt(float X) { return mix(bandsL.xyz, bandsR.xyz, side(X)); }  // graves, medios, agudos

// cuánto llega a X un golpe paneado en `pan`: al centro suena en todo el escritorio
float panGain(float pan, float X) {
    vec2 g = min(vec2(1.0), 2.0 * vec2(1.0 - pan, pan));
    return mix(1.0, mix(g.x, g.y, side(X)), stereo);
}

float hitAt(float X) {
    float v = 0.0;
    for (int i = 0; i < 8; i++) {
        vec4 p = pulseAt(i);
        if (p.y < 2.0) v = max(v, p.z * exp(-beatDecay * p.y) * panGain(p.x, X));
    }
    return v;
}

// destellos redondos que nacen y mueren en sitios distintos, sin rejilla visible
float sparkle(float X, float seed) {
    float v = 0.0;
    for (int k = 0; k < 9; k++) {
        float q = time * (1.1 + 0.13 * float(k)) + float(k) * 0.37, born = floor(q);
        float at = hash1(born * 3.1 + float(k) * 17.0 + seed);
        v += bell((X - at) / 0.014) * sin(PI * (q - born));
    }
    return v;
}

struct Light { vec3 num; float tot; float surge; float reach; };

void add(inout Light l, vec3 colour, float amount) { l.num += colour * amount; l.tot += amount; }

// ondas que nacen donde sonó el golpe y cruzan los monitores
void shockwaves(inout Light l, int mode, float X, float speed, float width) {
    for (int i = 0; i < 8; i++) {
        vec4 p = pulseAt(i);
        if (p.y > 2.0) continue;
        float front = bell((abs(X - p.x) - p.y * speed) / width) * exp(-3.0 * p.y) * p.z;
        add(l, tint(mode, p.w), front);
    }
}

// edge: 0 arriba, 1 derecha, 2 abajo, 3 izquierda.  u: vuelta del monitor 0..1
// X: 0..1 en todo el escritorio.  Y: 0 arriba, 1 abajo.  M: 0..1 en su monitor.
Light lightAt(int mode, int edge, float u, float X, float Y, float M) {
    Light l = Light(vec3(0.0), 0.0, 0.0, -1.0);
    vec3 s = soundAt(X);
    float hit = hitAt(X);
    float rise = 1.0 - Y;
    bool bottom = edge == 2, top = edge == 0, flank = edge == 1 || edge == 3;

#if MODE == 0
    {                                    // arcoíris
        add(l, tint(0, u - 0.07 * travel), 1.0);
    }
#elif MODE == 1
    {                             // cometa
        float v = u - 0.30 * travel;
        float tail = fract(-v);
        float glow = max(exp(-pow(tail / 0.55, 1.4)) * 0.9 * (1.0 - smoothstep(0.9, 1.0, tail)) + 0.10, bell(ringDist(v) / 0.035));
        add(l, tint(1, min(tail, (1.0 - tail) * 8.0)), glow);
    }
#elif MODE == 2
    {                             // gemelos
        float v = u + 0.22 * travel;
        float d = min(ringDist(v), ringDist(v - 0.5));
        add(l, tint(2, d * 4.0), bell(d / 0.11) * 0.88 + 0.12);
    }
#elif MODE == 3
    {                             // respiración
        float swell = 0.5 + 0.5 * cos(2.0 * PI * 3.0 * (u - 0.05 * travel));
        add(l, tint(3, swell), 0.30 + 0.70 * swell);
    }
#elif MODE == 4
    {                             // drop: 12 láseres
        float pos = fract(u - 0.40 * travel) * 12.0, f = fract(pos);
        float level = 0.55 + 0.45 * sin(floor(pos) * 2.4);
        add(l, tint(4, 0.5 + 0.5 * cos(PI * (pos - 0.5))), 0.08 + 0.92 * level * bell((f - 0.5) / 0.11));
    }
#elif MODE == 5
    {                             // escenario
        add(l, tint(5, 0.0), 0.06);
        shockwaves(l, 5, X, 1.2, 0.06);
        float meter = 0.6 * smoothstep(-0.10, 0.12, 0.95 * s.x - rise);
        add(l, tint(5, 0.5 * rise), meter);
        float spark = sparkle(X, 1.0) * s.z * pow(rise, 4.0);
        add(l, vec3(1.0), spark);
        l.surge = s.x;
    }
#elif MODE == 6
    {                             // arena: cada monitor un parlante
        vec3 own = soundAt(monitorPan);
        float cone = hitAt(monitorPan);
        add(l, tint(6, 0.0), 0.05);
        shockwaves(l, 6, X, 1.6, 0.055);
        float meter = 0.7 * smoothstep(-0.10, 0.12, 0.95 * own.x - rise) + cone;
        add(l, tint(6, 0.15 + 0.7 * monitorPan), meter);
        for (int k = 0; k < 5; k++) {
            float beam = 0.5 + 0.5 * sin(time * (0.7 + 0.29 * float(k)) + 2.4 * float(k));
            add(l, tint(6, fract(0.25 * float(k))), bell((X - beam) / 0.016) * (0.15 + 0.6 * s.z + 0.3 * s.y));
        }
        l.surge = max(cone, own.x);
    }
#elif MODE == 7
    {                             // escáner
        float turn = mod(sweep, 2.0 * PI), seen = acos(clamp(1.0 - 2.0 * X, -1.0, 1.0));
        float since = min(mod(turn - seen, 2.0 * PI), mod(turn + seen, 2.0 * PI));
        float beam = bell((X - 0.5 + 0.5 * cos(turn)) / (0.03 * (1.0 + hit)));
        float trail = max(beam, exp(-1.9 * since) * smoothstep(0.0, 0.2, since));
        add(l, tint(7, 1.0 - trail), 0.04 + trail);
        add(l, vec3(1.0), beam * hit);
        l.surge = beam * (0.3 + 0.7 * max(s.x, hit));
    }
#elif MODE == 8
    {                             // ecualizador
        float pos = X * bars, f = fract(pos) - 0.5, id = floor(pos);
        float band = abs((id + 0.5) / bars - 0.5) * 2.0;
        float level = band < 0.5 ? mix(s.x, s.y, band * 2.0) : mix(s.y, s.z, band * 2.0 - 1.0);
        float h = sat(level * (0.55 + 0.6 * drift(id * 0.37, time * 3.0, 1.0, 0.0)) + 0.35 * hit * (1.0 - band));
        float cap = (1.0 - smoothstep(0.20, 0.48, abs(f)));               // barra de luz, sin filo
        float vu = 0.7 * smoothstep(-0.08, 0.10, 0.9 * max(s.x, s.y) - rise);
        if (bottom) { add(l, tint(8, h), 0.05 + (0.15 + 0.85 * h) * cap); l.surge = h * cap; l.reach = 0.06 + 0.94 * h * cap; }
        else if (flank) { add(l, tint(8, rise), 0.04 + vu); l.surge = 0.5 * vu; }
        else add(l, tint(8, 1.0), 0.03 + 0.7 * s.z * sparkle(X, 3.0));
    }
#elif MODE == 9
    {                             // lluvia
        float lane = monitorIndex * 2.0 + (edge == 1 ? 1.0 : 0.0);
        add(l, tint(9, 0.5), top ? 0.06 + 0.18 * drift(X, time, 2.0, 0.0) + 0.4 * hit : 0.03);
        for (int k = 0; k < 6; k++) {
            float seed = lane * 7.0 + float(k), run = time * (0.45 + 0.35 * hash1(seed)) + hash1(seed + 50.0);
            float y = fract(run) * 1.9, tone = hash1(seed + floor(run) * 13.0);
            if (flank) {
                float behind = y - Y;
                add(l, tint(9, tone), bell(behind / 0.025) + 0.6 * exp(-max(behind, 0.0) / 0.12) * smoothstep(-0.02, 0.02, behind));
            } else if (bottom) {                        // salpica desde la esquina donde cayó
                for (int c = 0; c < 2; c++) {
                    float sd = (monitorIndex * 2.0 + float(c)) * 7.0 + float(k);
                    float rn = time * (0.45 + 0.35 * hash1(sd)) + hash1(sd + 50.0);
                    float age = max(0.0, fract(rn) * 1.9 - 1.0);
                    float from = c == 0 ? M : 1.0 - M;
                    add(l, tint(9, hash1(sd + floor(rn) * 13.0)), bell((from - age * 0.5) / 0.02) * exp(-5.0 * age) * smoothstep(0.0, 0.05, age));
                }
            }
        }
        l.surge = 0.5 * sat(l.tot);
    }
#elif MODE == 10
    {                            // fuego
        float heat = min(1.3, 0.45 + 0.5 * s.x + 0.4 * hit);
        float tongue = pow(drift(X, 3.0 * time, 12.0, 0.0), 1.5);
        float flame = smoothstep(0.0, 1.0, sat((heat * (0.35 + 0.5 * drift(Y + 5.0 * X, 4.0 * time, 1.2, 0.0)) - rise) / 0.45));
        if (bottom) { add(l, tint(10, 0.35 + 0.65 * sat(heat) * tongue), 0.5 + 0.5 * tongue); l.surge = sat(heat) * tongue; l.reach = 0.2 + 0.8 * sat(heat) * tongue; }
        else { add(l, tint(10, 0.35 * flame), 0.03 + flame); l.surge = 0.4 * heat * flame; }
    }
#elif MODE == 11
    {                            // tormenta
        float cloud = 0.06 + 0.14 * drift(X + 0.3 * Y, time * 0.6, 3.0, 0.0);
        add(l, tint(11, 0.3), cloud);
        for (int i = 0; i < 8; i++) {
            vec4 p = pulseAt(i);
            if (p.y > 2.0) continue;
            float flicker = exp(-18.0 * p.y) + 0.8 * bell((p.y - 0.17) / 0.05) + 0.35 * exp(-4.0 * p.y);
            float where = p.x + 0.35 * (p.w - 0.5);
            float jag = 0.35 + 0.65 * drift(X + Y, p.w * 40.0, 12.0, p.w * 9.0);
            float bolt = bell((X - where) / 0.09) * jag * flicker * p.z;
            add(l, mix(tint(11, 1.0), vec3(1.0), 0.6), bolt);
            add(l, tint(11, 0.5), 0.35 * bell((X - where) / 0.25) * flicker * p.z);
            l.surge = max(l.surge, sat(bolt));
        }
    }
#elif MODE == 12
    {                            // sirena
        float half_ = smoothstep(0.30, 0.70, M);
        if (mod(monitorIndex, 2.0) > 0.5) half_ = 1.0 - half_;
        float c = fract(siren);
        float a = smoothstep(0.0, 0.03, c) * (1.0 - smoothstep(0.11, 0.15, c)) + smoothstep(0.20, 0.23, c) * (1.0 - smoothstep(0.31, 0.35, c));
        float d = fract(c + 0.5);
        float b = smoothstep(0.0, 0.03, d) * (1.0 - smoothstep(0.11, 0.15, d)) + smoothstep(0.20, 0.23, d) * (1.0 - smoothstep(0.31, 0.35, d));
        float on = max(mix(a, b, half_), 0.6 * hit);
        add(l, tint(12, half_), 0.15 + on);
        l.surge = on * (0.4 + 0.6 * s.x);
    }
#else
    {                                                   // aurora
        float curtain = pow(drift(X, time * 0.5, 4.0, 0.0), 2.0);
        float hang = exp(-4.0 * Y) * (1.0 - smoothstep(0.7, 1.0, Y));
        add(l, tint(13, drift(X, 0.3 * time, 1.5, 2.0)), 0.02 + (0.25 + 0.75 * curtain) * hang * (0.8 + 0.3 * s.y + 0.4 * hit));
        l.surge = 0.3 * curtain * hang;
        if (top) l.reach = 0.25 + 0.75 * curtain;
    }
#endif

    if (music > 0.0 && mode != 5 && mode != 6) {        // el pulso común de la música
        float punch = max(s.x, hit);
        l.surge = max(l.surge, punch * music);
        float dim = mix(1.0, beatFloor + (1.0 - beatFloor) * max(punch, s.y), music);
        l.num *= dim; l.tot *= dim;
    }
    return l;
}

// luz premultiplicada de UN borde a distancia d
vec4 shine(Light l, float d) {
    float surge = sat(l.surge);
    float reach = l.reach < 0.0 ? mix(thickness, surgeThickness, surge) : max(0.05, l.reach) * surgeThickness;
    float t = sat(1.0 - d / reach);
    float a = pow(t, falloff) * mix(peak, 1.0, surge) * min(l.tot, 1.0);
    vec3 col = l.num / max(l.tot, 1e-4);
    col = mix(col, vec3(1.0), whiteHot * surge * surge * pow(t, 6.0));
    return vec4(col, a);
}

// p: posición en píxeles reales dentro del monitor. Da color premultiplicado.
vec4 glowAt(vec2 p) {
    float W = monitor.z, H = monitor.w, loop = 2.0 * (W + H);
    bool left = p.x < 0.5 * W, upper = p.y < 0.5 * H;
    float dv = left ? p.x : W - p.x, dh = upper ? p.y : H - p.y;
    float deep = surgeThickness;
    float X = (monitor.x + p.x - desk.x) / desk.z;
    float Xv = (monitor.x + (left ? 0.0 : W) - desk.x) / desk.z;
    float uh = (upper ? p.x : 2.0 * W + H - p.x) / loop + monitorIndex * 0.31;
    float uv = (left ? loop - p.y : W + p.y) / loop + monitorIndex * 0.31;
    if (dh >= deep && dv >= deep) return vec4(0.0);     // centro de la pantalla: nada que dibujar
    vec4 h = vec4(0.0), v = vec4(0.0);
    if (dh < deep) h = shine(lightAt(MODE, upper ? 0 : 2, uh, X, upper ? 0.0 : 1.0, p.x / W), dh);
    if (dv < deep) v = shine(lightAt(MODE, left ? 3 : 1, uv, Xv, p.y / H, left ? 0.0 : 1.0), dv);
    // dos luces que se suman: en la esquina se funden, sin diagonal ni corte
    float a = h.a + v.a - h.a * v.a;
    vec3 col = (h.rgb * h.a + v.rgb * v.a) / max(h.a + v.a, 1e-5);
    return vec4(col * a, a) * glowOpacity;
}

// ruido de medio nivel: borra las bandas del degradado de 8 bits
float dither(vec2 f) { return (fract(52.9829189 * fract(dot(f, vec2(0.06711056, 0.00583715)))) - 0.5) / 255.0; }
// ===== FIN CORE =====

void main() {
    vec4 c = glowAt(view.xy + qt_TexCoord0 * view.zw);
    if (c.a > 0.0) c = clamp(c + dither(gl_FragCoord.xy), 0.0, 1.0);
    fragColor = vec4(min(c.rgb, vec3(c.a)), c.a) * qt_Opacity;   // premultiplicado
}
