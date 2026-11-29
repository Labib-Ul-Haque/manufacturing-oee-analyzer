import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta


def generate_synthetic_manufacturing_data(
    output_path: str = "data/sample_manufacturing_data.csv",
    days: int = 45,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generates a physically consistent synthetic manufacturing dataset.
    Clearly labeled as synthetic data for portfolio and simulation purposes.
    """
    rng = np.random.default_rng(seed)

    machines = [
        {"id": "MCH-101", "name": "CNC Milling Center A1", "ideal_cycle_sec": 18.0, "base_temp": 58.0, "base_vib": 1.8},
        {"id": "MCH-102", "name": "Robotic Spot Welder R2", "ideal_cycle_sec": 12.0, "base_temp": 64.0, "base_vib": 2.4},
        {"id": "MCH-103", "name": "Hydraulic Press H3", "ideal_cycle_sec": 15.0, "base_temp": 71.0, "base_vib": 3.1},
        {"id": "MCH-104", "name": "Injection Molder IM4", "ideal_cycle_sec": 22.0, "base_temp": 82.0, "base_vib": 1.5},
        {"id": "MCH-105", "name": "Automated Packaging Line P5", "ideal_cycle_sec": 6.0, "base_temp": 42.0, "base_vib": 1.2},
    ]

    shifts = ["Shift 1 (06:00-14:00)", "Shift 2 (14:00-22:00)", "Shift 3 (22:00-06:00)"]
    downtime_categories = [
        "Mechanical failure",
        "Electrical failure",
        "Material shortage",
        "Setup and changeover",
        "Operator-related downtime",
        "Maintenance",
        "Other",
    ]
    # Realistic industrial weights (Setup & Mechanical happen more often than Electrical)
    dt_weights = [0.24, 0.10, 0.16, 0.25, 0.11, 0.09, 0.05]

    start_date = datetime(2026, 9, 1)
    records = []

    for day_offset in range(days):
        current_date = (start_date + timedelta(days=day_offset)).strftime("%Y-%m-%d")

        for shift in shifts:
            # Night shift slightly lower speed efficiency
            shift_perf_factor = 0.96 if "Shift 3" in shift else 1.0

            for m in machines:
                planned_time_min = 480.0  # 8-hour standard shift

                # Simulate occasional zero-downtime runs (25% probability)
                if rng.random() < 0.25:
                    downtime_min = 0.0
                    dt_category = "None"
                else:
                    dt_category = rng.choice(downtime_categories, p=dt_weights)
                    if dt_category in ["Mechanical failure", "Electrical failure"]:
                        downtime_min = float(np.round(rng.uniform(35.0, 135.0), 1))
                    elif dt_category == "Setup and changeover":
                        downtime_min = float(np.round(rng.uniform(15.0, 55.0), 1))
                    else:
                        downtime_min = float(np.round(rng.uniform(10.0, 65.0), 1))

                operating_time_min = round(planned_time_min - downtime_min, 1)

                # Performance factor (actual speed vs ideal cycle time)
                perf_ratio = np.clip(rng.normal(0.91 * shift_perf_factor, 0.045), 0.72, 0.99)
                max_possible_units = (operating_time_min * 60.0) / m["ideal_cycle_sec"]
                total_units = int(np.floor(max_possible_units * perf_ratio))

                # Quality yield (higher scrap rate right after mechanical/setup issues)
                base_defect_rate = 0.045 if dt_category in ["Mechanical failure", "Setup and changeover"] else 0.018
                defect_rate = np.clip(rng.normal(base_defect_rate, 0.008), 0.002, 0.12)
                defective_units = int(np.round(total_units * defect_rate))
                good_units = max(0, total_units - defective_units)

                # Telemetry sensors (elevated temp/vibration correlate with mechanical/electrical faults)
                stress_spike = 1.0
                if dt_category == "Mechanical failure":
                    stress_spike = rng.uniform(1.22, 1.45)
                elif dt_category == "Electrical failure":
                    stress_spike = rng.uniform(1.15, 1.32)

                avg_temp_c = round(m["base_temp"] * stress_spike + rng.normal(0, 1.8), 1)
                vibration_mms = round(m["base_vib"] * stress_spike + rng.normal(0, 0.15), 2)

                records.append(
                    {
                        "data_source": "SYNTHETIC_SIMULATION",
                        "production_date": current_date,
                        "shift": shift,
                        "machine_id": m["id"],
                        "machine_name": m["name"],
                        "planned_production_time_min": planned_time_min,
                        "downtime_min": downtime_min,
                        "operating_time_min": operating_time_min,
                        "downtime_category": dt_category,
                        "ideal_cycle_time_sec": m["ideal_cycle_sec"],
                        "total_units": total_units,
                        "good_units": good_units,
                        "defective_units": defective_units,
                        "machine_temp_c": avg_temp_c,
                        "vibration_mms": vibration_mms,
                    }
                )

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df.to_csv(output_path, index=False)
    return df


if __name__ == "__main__":
    df_generated = generate_synthetic_manufacturing_data()
    print(f"Generated {len(df_generated)} synthetic production records at data/sample_manufacturing_data.csv")