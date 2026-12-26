import csv
import math


def evaluate_hull(
    hull_length_m: float,
    transom_chine_width_m: float,
    transom_height_m: float = 0.51,  # Стандартный транец L (508 мм)
    remote_steering: bool = True,
    deadrise_deg: float = 14.0,
) -> dict:
    """
    Расчет предельной мощности, массы ПЛМ и скорости по ISO 11592-1
    для глиссирующего корпуса длиной 4–6 м.
    """
    L_ft = hull_length_m * 3.28084
    W_ft = transom_chine_width_m * 3.28084
    H_in = transom_height_m * 39.3701
    factor_ft2 = L_ft * W_ft

    is_flat = deadrise_deg < 5.0

    # 1. Геометрический фактор (ABYC S-30 / 33 CFR 183.53)
    if factor_ft2 <= 35:
        geom_hp = 3.0
    elif factor_ft2 <= 39:
        geom_hp = 5.0
    elif factor_ft2 <= 42:
        geom_hp = 7.5
    elif factor_ft2 <= 45:
        geom_hp = 10.0
    elif factor_ft2 <= 52:
        geom_hp = 15.0
    else:
        if remote_steering and H_in >= 20.0:
            raw_hp = 2.0 * factor_ft2 - 90.0
        elif not is_flat:
            raw_hp = 0.8 * factor_ft2 - 25.0
        else:
            raw_hp = 0.5 * factor_ft2 - 15.0
        geom_hp = math.ceil(raw_hp / 5.0) * 5.0

    # 2. Ограничение ТР ТС 026/2012 (румпель <= 30 л.с. / 22.1 кВт)
    max_hp = (
        min(geom_hp, 30.0)
        if (not remote_steering and geom_hp > 30.0)
        else geom_hp
    )
    max_kw = round(max_hp * 0.7355, 2)

    # 3. Оценочная масса корпуса порожнем (эмпирика для жесткого корпуса 4-6 м)
    est_hull_mass_kg = round(18.0 * (hull_length_m**2) - 45.0 * hull_length_m + 110.0, 0)

    # 4. Консервативная масса ПЛМ (4-тактный) для расчетов ISO 12217-3 / 11592
    est_engine_mass_kg = round(18.0 + 1.65 * max_hp, 1)

    # 5. Расчетная скорость в испытательной нагрузке (судно + ПЛМ + 150 кг экипаж)
    test_disp_kg = est_hull_mass_kg + est_engine_mass_kg + 150.0
    crouch_c = 175.0 if deadrise_deg >= 12.0 else 185.0
    vmax_knots = round(
        crouch_c * math.sqrt(max_hp / test_disp_kg) * 0.868976, 1
    )
    vmax_kmh = round(vmax_knots * 1.852, 1)

    return {
        "L_m": round(hull_length_m, 2),
        "B_tr_m": round(transom_chine_width_m, 2),
        "factor_ft2": round(factor_ft2, 1),
        "max_hp": int(max_hp),
        "max_kw": max_kw,
        "hull_kg": int(est_hull_mass_kg),
        "engine_kg": est_engine_mass_kg,
        "vmax_kn": vmax_knots,
        "vmax_kmh": vmax_kmh,
        "iso_turn_test": "Да (>=30 уз)" if vmax_knots >= 30.0 else "Нет (<30 уз)",
    }


def generate_matrix_4_to_6m(csv_filename: str = "power_matrix_4_6m.csv"):
    # Типовые пары (Длина корпуса LH, Ширина транца по скулам Bск) для глиссирующих лодок
    presets = [
        (4.00, 1.50),
        (4.25, 1.58),
        (4.50, 1.65),
        (4.75, 1.72),
        (5.00, 1.80),
        (5.25, 1.88),
        (5.50, 1.95),
        (5.75, 2.02),
        (6.00, 2.10),
    ]

    rows = [
        evaluate_hull(L, B, transom_height_m=0.51, remote_steering=True)
        for L, B in presets
    ]

    header = (
        f"{'L (м)':<6} | {'Bтр (м)':<7} | {'Фактор':<6} | "
        f"{'Макс л.с.':<9} | {'кВт':<6} | {'Масса ПЛМ':<9} | "
        f"{'Vmax (уз/кмч)':<14} | {'Тест ISO 11592'}"
    )
    print(header)
    print("-" * len(header))

    for r in rows:
        speed_str = f"{r['vmax_kn']} / {r['vmax_kmh']}"
        print(
            f"{r['L_m']:<6.2f} | {r['B_tr_m']:<7.2f} | {r['factor_ft2']:<6.1f} | "
            f"{r['max_hp']:<9d} | {r['max_kw']:<6.2f} | {r['engine_kg']:<7.1f} кг | "
            f"{speed_str:<14} | {r['iso_turn_test']}"
        )

    with open(csv_filename, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter=";")
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nТаблица сохранена в файл: {csv_filename}")


if __name__ == "__main__":
    generate_matrix_4_to_6m()

