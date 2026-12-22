#!/usr/bin/env python3
"""
CompostIOT — Presupuesto energético del Nodo Emisor (LILYGO T3 V1.6.1, SX1278 433 MHz)
alimentado por celdas 18650.  Python 3 puro, sin dependencias:

    python3 specs/energia/presupuesto_energetico.py

Cada parámetro lleva una etiqueta de origen:
  [DS:<doc>]   valor leído de hoja de datos (ver specs/energia/analisis_alimentacion_18650.md §0)
  [SCH]        esquemático oficial LilyGO T3_V1.6.1.pdf
  [FW]         firmware del repositorio (firmware/src/emisor, include/)
  [CALC]       calculado aquí a partir de otros valores
  [SUP]        supuesto de diseño explícito (no viene de hoja de datos)
  [MEDIR]      dato desconocido: el valor es un marcador para el cálculo y DEBE medirse

Corrientes en mA, tiempos en s.  "nom" = condiciones normales, "peor" = desfavorables.
"""
import math

# ---------------------------------------------------------------------------
# 1. Parámetros de componentes
# ---------------------------------------------------------------------------
P = {
    # ESP32-PICO-D4 (ESP32 Series Datasheet v5.3, Tabla 4-2)
    "esp_240":   (50.0, 68.0),   # [DS:ESP32] Modem-sleep 240 MHz doble núcleo: 30–68 mA (nom = punto medio [SUP])
    "esp_80":    (25.0, 31.0),   # [DS:ESP32] Modem-sleep 80 MHz doble núcleo: 20–31 mA
    "esp_light": (0.8, 0.8),     # [DS:ESP32] Light-sleep 0.8 mA
    "esp_deep":  (0.010, 0.010), # [DS:ESP32] Deep-sleep RTC timer + RTC memory 10 µA
    # SX1278 (SX1276/77/78/79 datasheet Rev.4, Tablas 6 y 10)
    "sx_sleep":  (0.0002, 0.001),  # [DS:SX127x] IDDSL 0.2 µA typ / 1 µA máx
    "sx_stby":   (1.6, 1.8),       # [DS:SX127x] IDDST 1.6 / 1.8 mA
    "sx_tx17":   (90.0, 90.0),     # [DS:SX127x] IDDT_H_L, PA_BOOST +17 dBm, bandas 2/3 (433 MHz): 90 mA typ
    "sx_tx20":   (120.0, 120.0),   # [DS:SX127x] +20 dBm PA_BOOST: 120 mA (referencia)
    # DS18B20 (Maxim 19-7487 Rev 6)
    "ds_act":    (1.0, 1.5),       # [DS:DS18B20] IDD activo 1 / 1.5 mA
    "ds_stby":   (0.00075, 0.003), # [DS:DS18B20] IDDS 750 nA typ (≤70 °C); 3 µA típico a 125 °C (peor)
    "ds_idq":    (0.005, 0.005),   # [DS:DS18B20] IDQ 5 µA con DQ en alto (pull-up 4.7 k a 3V3)
    # SSD1306 (Solomon Systech Rev 1.1)
    "oled_sleep": (0.020, 0.020),  # [DS:SSD1306] ICC,SLEEP ≤10 µA + IDD,SLEEP ≤10 µA (solo máximos)
    "oled_on":   (3.0, 10.0),      # [MEDIR] encendida con texto (bomba de carga interna); sin dato de hoja
    # Placa T3 V1.6.1 (esquemático)
    "div_bat_R": 200e3,            # [SCH] R42 + R43 = 100 k + 100 k, del lado de la celda (antes del interruptor)
    "ldo_iq":    (0.040, 0.060),   # [MEDIR] ME6211 (U8) Iq: hoja de datos NO recuperada; valor marcador
    "chg_leak":  (0.001, 0.005),   # [MEDIR] TP4054 (U11) corriente desde BAT sin VBUS: hoja NO recuperada
    "led_g":     (0.65, 1.0),      # [CALC] LED verde IO25 con R20 2 k: (3.3 V - ~2.0 V)/2 k (Vf [SUP])
    # Módulos externos
    "yl38":      (5.0, 8.0),       # [MEDIR] YL-38 (LM393 + LED + divisores); 5 mA es la estimación del README
    "prot_iq":   (0.003, 0.006),   # [MEDIR] protección DW01A + FS8205A: hoja NO recuperada; marcador
    "sd_idle":   (0.0, 0.0),       # [MEDIR] microSD inactiva en 3V3; 0 = sin tarjeta (ver sensibilidad)
    "sd_write":  (40.0, 100.0),    # [MEDIR] escritura microSD; depende de la tarjeta
    # Modificación con temporizador de corte TPL5110 + P-MOSFET AO3401A
    "tpl_idd":   (0.000035, 0.000050),  # [DS:TPL5110] IDD 35 nA typ / 50 nA máx
    "pmos_idss": (0.0001, 0.001),       # [DS:AO3401A] IDSS ≤ 1 µA a VDS = -30 V (nom [SUP] 0.1 µA a 4 V)
}

V_BAT_NOM = 3.7    # [SUP] tensión media de descarga de una celda Li-ion para pasar a energía
V_BAT_MAX = 4.2    # [DS:NCR18650B] tensión de carga

# Tiempo en aire de la trama (ver t_air()): SF9 / BW125 / CR4-5 / preámbulo 8 / cabecera explícita / CRC
FRAME_LEN_NOM = 46   # [FW] "CIOT|v1|NODO-01|143|59.1|53.8|7.12|B|3.94*D514"
FRAME_LEN_MAX = 51   # [FW] campos al máximo (SEQ 5 dígitos, -10.0, 100.0, 14.00)


def t_air(pl, sf=9, bw=125e3, cr=1, npre=8, crc=1, ih=0):
    """Tiempo en aire LoRa, fórmula de la hoja SX1276 §4.1.1.7 [DS:SX127x]."""
    de = 1 if (2 ** sf / bw) > 16e-3 else 0
    ts = 2 ** sf / bw
    n = 8 + max(math.ceil((8 * pl - 4 * sf + 28 + 16 * crc - 20 * ih) / (4 * (sf - 2 * de))) * (cr + 4), 0)
    return (npre + 4.25) * ts + n * ts


# ---------------------------------------------------------------------------
# 2. Consumo en reposo (deep sleep) de la placa completa, alimentada por JST
# ---------------------------------------------------------------------------
def sleep_current_tpl(k):
    """Con TPL5110: la placa entera queda sin alimentación entre ciclos (divisor R42/R43,
    ME6211 y TP4054 quedan aguas abajo del MOSFET). Solo quedan TPL5110, fuga del
    MOSFET y la protección de la celda."""
    i = 1 if k == "peor" else 0
    parts = {"TPL5110": P["tpl_idd"][i], "AO3401A IDSS": P["pmos_idss"][i],
             "Protección celda [MEDIR]": P["prot_iq"][i]}
    return parts, sum(parts.values())


def sleep_current(k, sd_idle=None, vbat=V_BAT_NOM):
    i = 1 if k == "peor" else 0
    parts = {
        "ESP32 deep sleep": P["esp_deep"][i],
        "SX1278 sleep": P["sx_sleep"][i],
        "SSD1306 sleep": P["oled_sleep"][i],
        "DS18B20 standby + IDQ": P["ds_stby"][i] + P["ds_idq"][i],
        "Divisor batería R42/R43": (V_BAT_MAX if k == "peor" else vbat) / P["div_bat_R"] * 1e3,
        "LDO ME6211 Iq [MEDIR]": P["ldo_iq"][i],
        "TP4054 fuga BAT [MEDIR]": P["chg_leak"][i],
        "Protección celda [MEDIR]": P["prot_iq"][i],
        "microSD inactiva [MEDIR]": P["sd_idle"][i] if sd_idle is None else sd_idle,
    }
    return parts, sum(parts.values())


# ---------------------------------------------------------------------------
# 3. Perfiles de ciclo activo (despertar por temporizador)
#    Cada fase: (nombre, duración s, {componente: corriente mA})
# ---------------------------------------------------------------------------
def profile_actual(k):
    """Firmware actual con POWER_BATTERY 1 (main.cpp): OLED 8 s, radio en standby, 240 MHz."""
    i = 1 if k == "peor" else 0
    esp = P["esp_240"][i]
    ta = t_air(FRAME_LEN_MAX if k == "peor" else FRAME_LEN_NOM)
    return [
        ("Arranque ROM + bootloader + app [MEDIR]", 0.30 if k == "nom" else 0.45, {"ESP32": esp}),
        ("setup: delay(50) + OLED + LoRa.begin + SD.begin", 0.12, {"ESP32": esp, "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
        ("DS18B20 conversión 12 bit (espera activa)", 0.75, {"ESP32": esp, "DS18B20": P["ds_act"][i], "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
        ("Higrómetro: 100 ms + 32 muestras", 0.107, {"ESP32": esp, "YL-38": P["yl38"][i], "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
        ("ADC pH + batería", 0.012, {"ESP32": esp, "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
        ("TX LoRa +17 dBm", ta, {"ESP32": esp, "SX": P["sx_tx17"][i], "LED": P["led_g"][i], "OLED": P["oled_on"][i]}),
        ("Registro microSD [MEDIR]", 0.10, {"ESP32": esp, "SD": P["sd_write"][i], "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
        ("OLED visible BATTERY_OLED_ON_MS = 8000", 8.0, {"ESP32": esp, "OLED": P["oled_on"][i], "SX": P["sx_stby"][i]}),
    ]


def profile_optim(k, sd=False):
    """Firmware optimizado SIN cambiar hardware: 80 MHz, OLED apagada en despertares por
    temporizador, radio dormida hasta transmitir, light-sleep durante la conversión del DS18B20."""
    i = 1 if k == "peor" else 0
    esp = P["esp_80"][i]
    ta = t_air(FRAME_LEN_MAX if k == "peor" else FRAME_LEN_NOM)
    ph = [
        ("Arranque ROM + bootloader + app [MEDIR]", 0.30 if k == "nom" else 0.45, {"ESP32": P["esp_240"][i]}),
        ("setup mínimo + LoRa.begin -> LoRa.sleep", 0.05, {"ESP32": esp}),
        ("DS18B20 conversión (ESP32 en light-sleep)", 0.75, {"ESP32": P["esp_light"][i], "DS18B20": P["ds_act"][i]}),
        ("Higrómetro: 100 ms + 32 muestras", 0.107, {"ESP32": esp, "YL-38": P["yl38"][i]}),
        ("ADC pH + batería", 0.012, {"ESP32": esp}),
        ("TX LoRa +17 dBm (standby->TX)", ta + 0.005, {"ESP32": esp, "SX": P["sx_tx17"][i]}),
    ]
    if sd:
        ph.append(("Registro microSD [MEDIR]", 0.10, {"ESP32": esp, "SD": P["sd_write"][i]}))
    return ph


def cycle_charge(phases):
    """Carga por ciclo activo en mA·s y duración."""
    q = sum(t * sum(c.values()) for _, t, c in phases)
    t = sum(t for _, t, _ in phases)
    return q, t


def avg_current(phases, interval_s, i_sleep):
    q, t = cycle_charge(phases)
    return (q + i_sleep * max(interval_s - t, 0)) / interval_s


# ---------------------------------------------------------------------------
# 4. Sonda de pH CWT-Soil-PH-V5 (alimentación 10–30 V) — consumo y precalentamiento DESCONOCIDOS
# ---------------------------------------------------------------------------
def ph_avg_current(i12_ma, t_on_s, every_s, v12=12.0, eta=0.85, vbat=V_BAT_NOM, extra_esp=0.010):
    """Corriente media extra en la celda por encender la sonda de pH t_on_s cada every_s.
    i12_ma [MEDIR]; eta del elevador [SUP, verificar con curva TPS61040]; durante el
    precalentamiento el ESP32 duerme (deep sleep con gpio_hold sobre el MOSFET)."""
    i_bat = v12 * i12_ma / (eta * vbat)
    return (i_bat + extra_esp) * t_on_s / every_s


# ---------------------------------------------------------------------------
# 5. Celdas 18650 y capacidad útil
# ---------------------------------------------------------------------------
CELLS = {
    "Panasonic NCR18650B (3200 mAh mín.)": 3200,  # [DS:NCR18650B] Rated capacity min 3200 mAh @20 °C
    "Samsung INR18650-25R (2500 mAh)": 2500,       # [DS:25R] Standard 0.2C 2500 mAh
    "Celda 3500 mAh (35E / MJ1) [no verificada]": 3500,  # hoja no recuperada en esta sesión
}
K = {
    #                  corte LDO   envejec.   reserva   autodescarga (%/mes)
    "nom":  dict(k_cut=0.90, k_age=1.00, k_res=0.80, sd_month=0.02),
    "peor": dict(k_cut=0.85, k_age=0.80, k_res=0.80, sd_month=0.05),
}
# k_cut  [SUP] fracción de la capacidad entregada antes de ~3.4 V (dropout del ME6211 + Si2307)
# k_age  [SUP] pérdida por envejecimiento/temperatura en el periodo
# k_res  [SUP] 20 % de reserva de diseño (no descargar hasta la protección)
# sd_month [SUP] autodescarga típica Li-ion; ver dato 25R a 60 °C en el análisis (§3.4)


def autonomy_days(i_avg_ma, n_par, cell_mah, k):
    c = K[k]
    c_use = n_par * cell_mah * c["k_cut"] * c["k_age"] * c["k_res"]
    i_sd = n_par * cell_mah * c["sd_month"] / (30.4 * 24)   # autodescarga como corriente equivalente
    return c_use / ((i_avg_ma + i_sd) * 24)


# ---------------------------------------------------------------------------
# 6. Informe
# ---------------------------------------------------------------------------
def fmt_ua(x):
    return f"{x * 1000:8.1f} µA"


def main():
    print("=" * 78)
    print("TIEMPO EN AIRE LoRa SF9/BW125/CR4-5/pre 8/CRC")
    for pl in (FRAME_LEN_NOM, FRAME_LEN_MAX):
        print(f"  PL = {pl} B -> {t_air(pl) * 1000:6.1f} ms")
    print(f"  SF8 (referencia, PL {FRAME_LEN_NOM}) -> {t_air(FRAME_LEN_NOM, sf=8) * 1000:6.1f} ms")
    print(f"  SF10 (referencia, PL {FRAME_LEN_NOM}) -> {t_air(FRAME_LEN_NOM, sf=10) * 1000:6.1f} ms")

    print("=" * 78)
    print("CORRIENTE EN DEEP SLEEP (placa completa por JST, sin pH)")
    sl = {}
    for k in ("nom", "peor"):
        parts, tot = sleep_current(k)
        sl[k] = tot
        print(f"  [{k}]")
        for n, v in parts.items():
            print(f"     {n:32s}{fmt_ua(v)}")
        print(f"     {'TOTAL':32s}{fmt_ua(tot)}")
    for k in ("nom", "peor"):
        parts, tot = sleep_current_tpl(k)
        sl["tpl_" + k] = tot
        print(f"  [{k}] con TPL5110 cortando la placa: {fmt_ua(tot)}  " + ", ".join(f"{n} {v*1000:.3f} µA" for n, v in parts.items()))

    print("=" * 78)
    print("CARGA POR CICLO ACTIVO")
    profs = {
        "A: firmware actual (POWER_BATTERY 1)": profile_actual,
        "B: firmware optimizado, sin SD": lambda k: profile_optim(k, sd=False),
        "C: firmware optimizado, con SD": lambda k: profile_optim(k, sd=True),
        "D: TPL5110 + firmware optimizado": lambda k: profile_optim(k, sd=False),
    }
    qd = {}
    for name, f in profs.items():
        for k in ("nom", "peor"):
            ph = f(k)
            q, t = cycle_charge(ph)
            qd[(name, k)] = ph
            print(f"  {name} [{k}]: {q:7.1f} mA·s en {t:5.2f} s (media activa {q / t:5.1f} mA)")
            if k == "nom":
                for n, tt, c in ph:
                    print(f"       {n:48s}{tt * 1000:7.0f} ms {sum(c.values()):7.2f} mA {tt * sum(c.values()):7.2f} mA·s")

    print("=" * 78)
    print("CORRIENTE MEDIA (sin pH) vs INTERVALO")
    print(f"  {'perfil':40s}{'k':>5s}" + "".join(f"{m:>9d}min" for m in (5, 10, 15, 20, 30)))
    for name in profs:
        for k in ("nom", "peor"):
            isl = sl["tpl_" + k] if name.startswith("D") else sl[k]
            row = [avg_current(qd[(name, k)], m * 60, isl) for m in (5, 10, 15, 20, 30)]
            print(f"  {name:40s}{k:>5s}" + "".join(f"{v:9.3f}mA " for v in row))

    print("=" * 78)
    print("SENSIBILIDAD: microSD presente e inactiva (perfil C, 15 min, nom)")
    for sd in (0.05, 0.2, 0.5, 1.0):
        _, tot = sleep_current("nom", sd_idle=sd)
        print(f"  I_SD = {sd * 1000:5.0f} µA -> media {avg_current(qd[('C: firmware optimizado, con SD', 'nom')], 900, tot):.3f} mA")

    print("=" * 78)
    print("pH CWT-Soil-PH-V5: corriente media EXTRA en la celda (elevador 12 V, eta 0.85)")
    print(f"  {'I@12V':>7s} {'t_on':>6s}" + "".join(f"{'c/' + str(m) + 'min':>11s}" for m in (15, 60, 180)))
    for i12 in (5, 10, 20, 40):
        for ton in (10, 30, 60, 300):
            row = [ph_avg_current(i12, ton, m * 60) for m in (15, 60, 180)]
            print(f"  {i12:5d}mA {ton:5d}s" + "".join(f"{v:9.3f}mA " for v in row))

    print("=" * 78)
    print("AUTONOMÍA (días) — configuraciones 1S·NP (misma tensión, capacidad x N)")
    scen = [
        ("A actual, 5 min, sin pH", ("A: firmware actual (POWER_BATTERY 1)", 300), 0.0),
        ("B optim., 15 min, sin pH", ("B: firmware optimizado, sin SD", 900), 0.0),
        ("B + pH 10 mA·30 s cada 60 min", ("B: firmware optimizado, sin SD", 900), ph_avg_current(10, 30, 3600)),
        ("B + pH 10 mA·60 s cada 15 min", ("B: firmware optimizado, sin SD", 900), ph_avg_current(10, 60, 900)),
        ("B + pH 20 mA·300 s cada 60 min", ("B: firmware optimizado, sin SD", 900), ph_avg_current(20, 300, 3600)),
        ("D TPL5110, 15 min, sin pH", ("D: TPL5110 + firmware optimizado", 900), 0.0),
        ("D + pH 10 mA·30 s cada 60 min", ("D: TPL5110 + firmware optimizado", 900), ph_avg_current(10, 30, 3600, extra_esp=0.0)),
    ]
    for cell, mah in CELLS.items():
        print(f"  {cell}")
        print(f"    {'escenario':34s}{'k':>5s}{'I_media':>10s}" + "".join(f"{str(n) + 'P':>8s}" for n in (1, 2, 3, 4)))
        for label, (pname, interval), iph in scen:
            for k in ("nom", "peor"):
                iph_k = iph * (1.0 if k == "nom" else 1.25)  # [SUP] +25 % elevador/temperatura en peor caso
                isl = sl["tpl_" + k] if pname.startswith("D") else sl[k]
                ia = avg_current(qd[(pname, k)], interval, isl) + iph_k
                d = [autonomy_days(ia, n, mah, k) for n in (1, 2, 3, 4)]
                print(f"    {label:34s}{k:>5s}{ia:9.3f}m" + "".join(f"{x:8.0f}" for x in d))

    print("=" * 78)
    print("ENERGÍA ÚTIL POR CONFIGURACIÓN (NCR18650B, 3.6 V nominal [DS])")
    for n in (1, 2, 3, 4):
        wh = n * 3.2 * 3.6
        print(f"  1S{n}P: {n * 3200:5d} mAh @3.6 V = {wh:5.1f} Wh | {n}S1P: 3200 mAh @{3.6 * n:4.1f} V = {wh:5.1f} Wh")


if __name__ == "__main__":
    main()
