from sqlalchemy import inspect, text

from backend.app import add_missing_columns
from backend.extensions import db


def test_adds_missing_activity_level_column_to_existing_db(app):
    # Stand vor activity_level: Tabelle ohne die Spalte, mit einem bestehenden Profil
    db.session.execute(text("DROP TABLE user_profile"))
    db.session.execute(text(
        "CREATE TABLE user_profile (id INTEGER PRIMARY KEY, age INTEGER NOT NULL, height_cm FLOAT NOT NULL, "
        "program_start_date DATE NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
    ))
    db.session.execute(text(
        "INSERT INTO user_profile VALUES (1, 49, 173, '2026-10-01', '2026-10-01 00:00:00', '2026-10-01 00:00:00')"
    ))
    db.session.commit()

    add_missing_columns()
    add_missing_columns()  # zweiter Lauf darf nichts tun

    assert "activity_level" in {c["name"] for c in inspect(db.engine).get_columns("user_profile")}
    assert db.session.execute(text("SELECT activity_level FROM user_profile")).scalar() == "buero"
    assert db.session.execute(text("SELECT strength_focus FROM user_profile")).scalar() == "none"
    assert db.session.execute(text("SELECT benchmark_interval_weeks FROM user_profile")).scalar() == 4
    assert db.session.execute(text("SELECT equipment_missing FROM user_profile")).scalar() == ""
    assert db.session.execute(text("SELECT equipment_profile FROM user_profile")).scalar() == "bodyweight"


def test_adds_status_column_and_old_log_entries_count_as_eaten(app):
    db.session.execute(text("DROP TABLE food_log_entries"))
    db.session.execute(text(
        "CREATE TABLE food_log_entries (id INTEGER PRIMARY KEY, entry_date DATE NOT NULL, meal VARCHAR(20) NOT NULL, "
        "food_id INTEGER, grams FLOAT, label VARCHAR(200) NOT NULL, kcal FLOAT NOT NULL, protein_g FLOAT NOT NULL, "
        "carbs_g FLOAT NOT NULL, fat_g FLOAT NOT NULL, created_at DATETIME NOT NULL)"
    ))
    db.session.execute(text(
        "INSERT INTO food_log_entries VALUES (1, '2026-10-01', 'snack', NULL, NULL, 'Gel', 100, 0, 25, 0, '2026-10-01 00:00:00')"
    ))
    db.session.commit()

    add_missing_columns()

    assert "status" in {c["name"] for c in inspect(db.engine).get_columns("food_log_entries")}
    assert db.session.execute(text("SELECT status FROM food_log_entries")).scalar() == "eaten"


def test_adds_ignored_column_and_old_activities_stay_visible(app):
    db.session.execute(text("DROP TABLE icu_activities"))
    db.session.execute(text(
        "CREATE TABLE icu_activities (id INTEGER PRIMARY KEY, icu_id VARCHAR(32) NOT NULL, day DATE NOT NULL, "
        "type VARCHAR(40) NOT NULL, name VARCHAR(200), moving_seconds INTEGER, joules FLOAT, calories FLOAT, "
        "training_load FLOAT, avg_watts FLOAT, weighted_watts FLOAT, avg_hr FLOAT, intensity FLOAT)"
    ))
    db.session.execute(text("INSERT INTO icu_activities (icu_id, day, type) VALUES ('i1', '2026-10-01', 'Ride')"))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT ignored FROM icu_activities")).scalar() == 0


def test_adds_evening_training_days_with_workday_default(app):
    db.session.execute(text("DROP TABLE user_profile"))
    db.session.execute(text(
        "CREATE TABLE user_profile (id INTEGER PRIMARY KEY, age INTEGER NOT NULL, height_cm FLOAT NOT NULL, "
        "program_start_date DATE NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL)"
    ))
    db.session.execute(text(
        "INSERT INTO user_profile VALUES (1, 49, 173, '2026-10-01', '2026-10-01 00:00:00', '2026-10-01 00:00:00')"
    ))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT evening_training_days FROM user_profile")).scalar() == "1,2,3,4"


def test_adds_max_meal_kcal_with_default_800(app):
    db.session.execute(text("ALTER TABLE user_profile DROP COLUMN max_meal_kcal"))
    db.session.execute(text(
        "INSERT INTO user_profile (id, age, height_cm, program_start_date, created_at, updated_at) "
        "VALUES (1, 49, 173, '2026-10-01', '2026-10-01 00:00:00', '2026-10-01 00:00:00')"
    ))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT max_meal_kcal FROM user_profile")).scalar() == 800


def test_adds_ftp_source_column_and_old_tests_count_as_manual(app):
    db.session.execute(text("DROP TABLE ftp_tests"))
    db.session.execute(text(
        "CREATE TABLE ftp_tests (id INTEGER PRIMARY KEY, test_date DATE NOT NULL, best_1min_power_watts FLOAT NOT NULL, "
        "ftp_watts INTEGER NOT NULL, manual_correction_pct FLOAT, created_at DATETIME NOT NULL)"
    ))
    db.session.execute(text("INSERT INTO ftp_tests VALUES (1, '2026-10-01', 300, 225, NULL, '2026-10-01 00:00:00')"))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT source FROM ftp_tests")).scalar() == "manual"


def test_adds_target_weight_column_to_existing_profile(app):
    db.session.execute(text("ALTER TABLE user_profile DROP COLUMN target_weight_kg"))
    db.session.commit()

    add_missing_columns()

    assert "target_weight_kg" in {c["name"] for c in inspect(db.engine).get_columns("user_profile")}


def test_existing_profile_keeps_friday_as_rest_day_after_upgrade(app):
    db.session.execute(text("ALTER TABLE user_profile DROP COLUMN rest_weekday"))
    db.session.execute(text(
        "INSERT INTO user_profile (id, age, height_cm, program_start_date, activity_level, strength_focus, "
        "benchmark_interval_weeks, equipment_missing, evening_training_days, created_at, updated_at) "
        "VALUES (1, 49, 173, '2026-10-01', 'buero', 'none', 4, '', '1,2,3,4', '2026-10-01 00:00:00', '2026-10-01 00:00:00')"
    ))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT rest_weekday FROM user_profile")).scalar() == 4


def test_adds_weight_only_column_to_existing_checkins(app):
    db.session.execute(text("ALTER TABLE checkins DROP COLUMN weight_only"))
    db.session.commit()

    add_missing_columns()

    assert "weight_only" in {c["name"] for c in inspect(db.engine).get_columns("checkins")}


def test_adds_row_variant_column_to_existing_benchmarks(app):
    db.session.execute(text("ALTER TABLE strength_benchmarks DROP COLUMN row_variant"))
    db.session.commit()

    add_missing_columns()

    assert "row_variant" in {c["name"] for c in inspect(db.engine).get_columns("strength_benchmarks")}


def test_adds_dashboard_columns_and_old_activities_keep_counting(app):
    for column in ("history", "trainer", "decoupling", "power_hr_z2", "power_hr_z2_mins"):
        db.session.execute(text(f"ALTER TABLE icu_activities DROP COLUMN {column}"))
    for column in ("ctl", "atl"):
        db.session.execute(text(f"ALTER TABLE icu_wellness DROP COLUMN {column}"))
    db.session.execute(text("INSERT INTO icu_activities (icu_id, day, type, ignored) VALUES ('i1', '2026-10-01', 'Ride', 0)"))
    db.session.commit()

    add_missing_columns()

    assert db.session.execute(text("SELECT history FROM icu_activities")).scalar() == 0
    assert {"ctl", "atl"} <= {c["name"] for c in inspect(db.engine).get_columns("icu_wellness")}
