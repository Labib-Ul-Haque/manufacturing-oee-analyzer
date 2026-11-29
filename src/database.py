import sqlite3
from pathlib import Path
import pandas as pd


class ManufacturingDatabase:
    """SQLite persistence manager for manufacturing production and OEE logs."""

    def __init__(self, db_path: str = "data/manufacturing.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize_schema()

    def _get_connection(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize_schema(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS production_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            data_source TEXT DEFAULT 'UPLOADED',
            production_date TEXT NOT NULL,
            shift TEXT NOT NULL,
            machine_id TEXT NOT NULL,
            machine_name TEXT NOT NULL,
            planned_production_time_min REAL NOT NULL,
            downtime_min REAL NOT NULL,
            operating_time_min REAL NOT NULL,
            downtime_category TEXT NOT NULL,
            ideal_cycle_time_sec REAL NOT NULL,
            total_units INTEGER NOT NULL,
            good_units INTEGER NOT NULL,
            defective_units INTEGER NOT NULL,
            machine_temp_c REAL,
            vibration_mms REAL
        );
        """
        with self._get_connection() as conn:
            conn.execute(query)
            conn.commit()

    def replace_production_logs(self, df: pd.DataFrame) -> None:
        """Replaces stored production logs with a validated dataset."""
        expected_cols = [
            "data_source",
            "production_date",
            "shift",
            "machine_id",
            "machine_name",
            "planned_production_time_min",
            "downtime_min",
            "operating_time_min",
            "downtime_category",
            "ideal_cycle_time_sec",
            "total_units",
            "good_units",
            "defective_units",
            "machine_temp_c",
            "vibration_mms",
        ]
        df_to_save = df.copy()
        if "data_source" not in df_to_save.columns:
            df_to_save["data_source"] = "USER_UPLOAD"
        for col in ["machine_temp_c", "vibration_mms"]:
            if col not in df_to_save.columns:
                df_to_save[col] = None

        with self._get_connection() as conn:
            conn.execute("DELETE FROM production_logs;")
            df_to_save[expected_cols].to_sql(
                "production_logs", conn, if_exists="append", index=False
            )
            conn.commit()

    def fetch_all_logs(self) -> pd.DataFrame:
        """Retrieves all production records from SQLite."""
        with self._get_connection() as conn:
            return pd.read_sql_query("SELECT * FROM production_logs;", conn)

    def is_empty(self) -> bool:
        with self._get_connection() as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM production_logs;")
            return cursor.fetchone()[0] == 0