from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from pytest_bdd import given, parsers, scenarios, then, when

from app.models.app_user_model import AppUserModel
from app.models.session_rate_model import SessionRateModel
from app.models.workout_rate_model import WorkoutRateModel
from app.models.workout_session_model import WorkoutSessionModel
from tests.postgres_fixtures import migrate_database


pytestmark = pytest.mark.postgres

scenarios("../features/rating_trigger_migrations.feature")

PARENT_REVISION = "1cd13e65858c"
RATING_REVISION = "7b2d9e4a6c81"
AUDIT_REVISION = "f3a8b91c4d02"
OWNERSHIP_MARKER = "alembic:7b2d9e4a6c81:created"
RATING_TABLES = ("session_rate", "workout_rate")
DATA_TABLES = ("app_user", "workout", "workout_session", "session_rate", "workout_rate", "audit")
LEGACY_BODIES = {
    "session_rate": """
BEGIN
    IF NOT EXISTS (SELECT 1 FROM workout_session
                   WHERE id = NEW.id_workout_session AND public) THEN
        RAISE EXCEPTION 'La sesión % no es pública y no se puede valorar', NEW.id_workout_session;
    END IF;
    RETURN NEW;
END;
""",
    "workout_rate": """
BEGIN
    IF NOT EXISTS (SELECT 1 FROM workout
                   WHERE id = NEW.id_workout AND public AND state) THEN
        RAISE EXCEPTION 'El ejercicio % debe ser público y estar activo para valorarlo', NEW.id_workout;
    END IF;
    RETURN NEW;
END;
""",
}


def install_legacy_objects(engine, functions=RATING_TABLES, triggers=RATING_TABLES, compact=False):
    with engine.begin() as connection:
        for table in functions:
            body = LEGACY_BODIES[table].replace("\n", " ") if compact else LEGACY_BODIES[table]
            connection.execute(text(
                f"CREATE FUNCTION public.fn_{table}_check_public() RETURNS trigger "
                f"LANGUAGE plpgsql AS $legacy$ {body} $legacy$"
            ))
        for table in triggers:
            connection.execute(text(
                f"CREATE TRIGGER trg_{table}_check_public BEFORE INSERT OR UPDATE "
                f"ON public.{table} FOR EACH ROW EXECUTE FUNCTION public.fn_{table}_check_public()"
            ))


def seed_catalog(db):
    user = AppUserModel(
        name="Rating client", email="ratings@example.com", password_hash="test", role="CLIENTE", status="ACTIVO",
    )
    db.add(user)
    db.flush()
    workout_specs = (
        ("public_workout", "Public exercise", True, True),
        ("private_workout", "Private exercise", False, True),
        ("inactive_workout", "Inactive exercise", True, False),
    )
    workout_ids = {
        key: db.execute(
            text(
                "INSERT INTO workout (name, type, public, state, created_by) "
                "VALUES (:name, 'DINAMICO', :public, :state, :created_by) RETURNING id"
            ),
            {"name": name, "public": public, "state": state, "created_by": user.id},
        ).scalar_one()
        for key, name, public, state in workout_specs
    }
    sessions = {
        "public_session": WorkoutSessionModel(user_id=user.id, session_date=date(2026, 1, 1), public=True),
        "private_session": WorkoutSessionModel(user_id=user.id, session_date=date(2026, 1, 2), public=False),
    }
    db.add_all(sessions.values())
    db.flush()
    workout_rate = WorkoutRateModel(id_workout=workout_ids["public_workout"], user_id=user.id, rate=5)
    session_rate = SessionRateModel(id_workout_session=sessions["public_session"].id, user_id=user.id, rate=5)
    db.add_all([workout_rate, session_rate])
    db.commit()
    return {
        "user": user.id, "workout_rate": workout_rate.id, "session_rate": session_rate.id,
        **workout_ids,
        **{name: row.id for name, row in sessions.items()},
    }


def snapshot(engine):
    with engine.connect() as connection:
        data = {
            table: [tuple(row) for row in connection.execute(text(f"SELECT * FROM public.{table} ORDER BY id"))]
            for table in DATA_TABLES
        }
        functions = [tuple(row) for row in connection.execute(text("""
            SELECT p.oid, p.proname, pg_get_functiondef(p.oid), obj_description(p.oid, 'pg_proc')
            FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.pronargs = 0
              AND p.proname IN ('fn_session_rate_check_public', 'fn_workout_rate_check_public')
            ORDER BY p.proname
        """))]
        triggers = [tuple(row) for row in connection.execute(text("""
            SELECT t.oid, t.tgname, t.tgenabled, pg_get_triggerdef(t.oid), obj_description(t.oid, 'pg_trigger')
            FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relname IN ('session_rate', 'workout_rate')
              AND NOT t.tgisinternal ORDER BY c.relname, t.tgname
        """))]
        versions = connection.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num")).scalars().all()
    return {"data": data, "functions": functions, "triggers": triggers, "versions": versions}


@pytest.fixture
def legacy_engine(postgres_database_factory):
    with postgres_database_factory() as engine:
        migrate_database(engine, PARENT_REVISION)
        migrate_database(engine, AUDIT_REVISION)
        with Session(engine) as db:
            seed_catalog(db)
        yield engine


@pytest.fixture(scope="module")
def migrated_engine(postgres_database_factory):
    with postgres_database_factory() as engine:
        migrate_database(engine, RATING_REVISION)
        migrate_database(engine, AUDIT_REVISION)
        yield engine


@pytest.fixture
def rating_catalog(migrated_engine):
    with migrated_engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as db:
            try:
                yield db, seed_catalog(db)
            finally:
                db.close()
                transaction.rollback()


def test_upgrade_from_empty_database_installs_both_triggers(migrated_engine):
    state = snapshot(migrated_engine)
    assert len(state["functions"]) == len(state["triggers"]) == 2
    assert {row[1] for row in state["triggers"]} == {
        "trg_session_rate_check_public", "trg_workout_rate_check_public",
    }
    assert all(row[2] == "O" for row in state["triggers"])
    assert all(row[-1] == OWNERSHIP_MARKER for row in state["functions"])
    assert all(row[-1] == OWNERSHIP_MARKER for row in state["triggers"])
    assert RATING_REVISION in state["versions"]
    assert AUDIT_REVISION in state["versions"]


@pytest.mark.parametrize("compact", [False, True])
def test_upgrade_adopts_legacy_objects_without_replacing_them(legacy_engine, compact):
    install_legacy_objects(legacy_engine, compact=compact)
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)

    after = snapshot(legacy_engine)
    assert after["data"] == before["data"]
    assert after["functions"] == before["functions"]
    assert after["triggers"] == before["triggers"]
    assert AUDIT_REVISION in after["versions"]
    assert RATING_REVISION in after["versions"]
    assert PARENT_REVISION not in after["versions"]
    migrate_database(legacy_engine, RATING_REVISION)
    assert snapshot(legacy_engine) == after


@pytest.mark.parametrize("functions, triggers", [
    ((), ()),
    (("session_rate",), ()),
    (("workout_rate",), ()),
    (RATING_TABLES, ()),
    (("session_rate",), ("session_rate",)),
    (("workout_rate",), ("workout_rate",)),
    (RATING_TABLES, ("session_rate",)),
    (RATING_TABLES, ("workout_rate",)),
])
def test_upgrade_completes_partially_installed_objects(legacy_engine, functions, triggers):
    install_legacy_objects(legacy_engine, functions=functions, triggers=triggers)
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)

    after = snapshot(legacy_engine)
    assert after["data"] == before["data"]
    assert len(after["functions"]) == len(after["triggers"]) == 2
    assert set(before["functions"]).issubset(after["functions"])
    assert set(before["triggers"]).issubset(after["triggers"])


@pytest.mark.parametrize("table", RATING_TABLES)
def test_upgrade_preserves_always_enabled_triggers(legacy_engine, table):
    install_legacy_objects(legacy_engine)
    with legacy_engine.begin() as connection:
        connection.execute(text(f"ALTER TABLE public.{table} ENABLE ALWAYS TRIGGER trg_{table}_check_public"))
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine)["triggers"] == before["triggers"]


@pytest.mark.parametrize("table", RATING_TABLES)
@pytest.mark.parametrize("change", ["body", "security_definer", "stable", "strict", "search_path", "return_type"])
def test_upgrade_rejects_incompatible_functions_atomically(legacy_engine, table, change):
    install_legacy_objects(legacy_engine)
    with legacy_engine.begin() as connection:
        if change == "return_type":
            connection.execute(text(f"DROP TRIGGER trg_{table}_check_public ON public.{table}"))
            connection.execute(text(f"DROP FUNCTION public.fn_{table}_check_public()"))
            connection.execute(text(
                f"CREATE FUNCTION public.fn_{table}_check_public() RETURNS integer "
                "LANGUAGE plpgsql AS $$ BEGIN RETURN 1; END; $$"
            ))
        elif change == "body":
            connection.execute(text(
                f"CREATE OR REPLACE FUNCTION public.fn_{table}_check_public() RETURNS trigger "
                "LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$"
            ))
        else:
            clauses = {
                "security_definer": "SECURITY DEFINER", "stable": "STABLE",
                "strict": "STRICT", "search_path": "SET search_path TO public",
            }
            connection.execute(text(f"ALTER FUNCTION public.fn_{table}_check_public() {clauses[change]}"))
    before = snapshot(legacy_engine)

    with pytest.raises(RuntimeError, match=f"fn_{table}_check_public function is incompatible"):
        migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine) == before


@pytest.mark.parametrize("table", RATING_TABLES)
@pytest.mark.parametrize("change", [
    "disabled", "replica", "after", "insert_only", "update_columns", "condition", "wrong_function", "arguments", "statement",
])
def test_upgrade_rejects_incompatible_triggers_atomically(legacy_engine, table, change):
    install_legacy_objects(legacy_engine)
    with legacy_engine.begin() as connection:
        if change in {"disabled", "replica"}:
            action = "DISABLE" if change == "disabled" else "ENABLE REPLICA"
            connection.execute(text(f"ALTER TABLE public.{table} {action} TRIGGER trg_{table}_check_public"))
        else:
            connection.execute(text(f"DROP TRIGGER trg_{table}_check_public ON public.{table}"))
            timing = "AFTER" if change == "after" else "BEFORE"
            events = "INSERT" if change == "insert_only" else "INSERT OR UPDATE"
            if change == "update_columns":
                events = "INSERT OR UPDATE OF rate"
            level = "STATEMENT" if change == "statement" else "ROW"
            condition = "WHEN (NEW.rate > 1)" if change == "condition" else ""
            function = f"fn_{table}_check_public"
            arguments = "'unexpected'" if change == "arguments" else ""
            if change == "wrong_function":
                function = "fn_test_unprotected_rating"
                connection.execute(text(
                    "CREATE FUNCTION public.fn_test_unprotected_rating() RETURNS trigger "
                    "LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$"
                ))
            connection.execute(text(
                f"CREATE TRIGGER trg_{table}_check_public {timing} {events} ON public.{table} "
                f"FOR EACH {level} {condition} EXECUTE FUNCTION public.{function}({arguments})"
            ))
    before = snapshot(legacy_engine)

    with pytest.raises(RuntimeError, match=f"trg_{table}_check_public trigger is incompatible"):
        migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine) == before


def test_upgrade_validates_all_objects_before_creating_missing_ones(legacy_engine):
    with legacy_engine.begin() as connection:
        connection.execute(text(
            "CREATE FUNCTION public.fn_workout_rate_check_public() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END; $$"
        ))
    before = snapshot(legacy_engine)

    with pytest.raises(RuntimeError, match="fn_workout_rate_check_public function is incompatible"):
        migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine) == before


def test_upgrade_rejects_changes_inside_message_literals(legacy_engine):
    body = LEGACY_BODIES["session_rate"].replace("no es pública", "no  es pública")
    with legacy_engine.begin() as connection:
        connection.execute(text(
            "CREATE FUNCTION public.fn_session_rate_check_public() RETURNS trigger "
            f"LANGUAGE plpgsql AS $$ {body} $$"
        ))
    before = snapshot(legacy_engine)

    with pytest.raises(RuntimeError, match="fn_session_rate_check_public function is incompatible"):
        migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine) == before


@pytest.mark.parametrize("preexisting", [False, True])
def test_downgrade_and_reapply_preserve_data_and_other_revisions(legacy_engine, preexisting):
    if preexisting:
        install_legacy_objects(legacy_engine)
    before = snapshot(legacy_engine)
    migrate_database(legacy_engine, RATING_REVISION)

    migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    reverted = snapshot(legacy_engine)
    assert reverted["data"] == before["data"]
    assert reverted["versions"] == before["versions"]
    assert reverted["functions"] == before["functions"]
    assert reverted["triggers"] == before["triggers"]
    migrate_database(legacy_engine, RATING_REVISION)
    restored = snapshot(legacy_engine)
    assert restored["data"] == before["data"]
    assert len(restored["functions"]) == len(restored["triggers"]) == 2


@pytest.mark.parametrize("functions, triggers", [
    ((), ()),
    (("session_rate",), ()),
    (("workout_rate",), ()),
    (RATING_TABLES, ()),
    (("session_rate",), ("session_rate",)),
    (("workout_rate",), ("workout_rate",)),
    (RATING_TABLES, ("session_rate",)),
    (RATING_TABLES, ("workout_rate",)),
    (RATING_TABLES, RATING_TABLES),
])
def test_downgrade_restores_each_partial_installation(legacy_engine, functions, triggers):
    install_legacy_objects(legacy_engine, functions=functions, triggers=triggers)
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)
    migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    assert snapshot(legacy_engine) == before
    migrate_database(legacy_engine, RATING_REVISION)
    migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)
    assert snapshot(legacy_engine) == before


def test_upgrade_and_downgrade_preserve_existing_object_comments(legacy_engine):
    install_legacy_objects(legacy_engine)
    with legacy_engine.begin() as connection:
        for table in RATING_TABLES:
            connection.execute(text(
                f"COMMENT ON FUNCTION public.fn_{table}_check_public() IS 'Existing visibility function'"
            ))
            connection.execute(text(
                f"COMMENT ON TRIGGER trg_{table}_check_public ON public.{table} IS 'Existing visibility trigger'"
            ))
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)
    migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    assert snapshot(legacy_engine) == before


def test_downgrade_preserves_unmarked_objects_on_an_already_recorded_revision(legacy_engine):
    migrate_database(legacy_engine, RATING_REVISION)
    with legacy_engine.begin() as connection:
        for table in RATING_TABLES:
            connection.execute(text(f"COMMENT ON FUNCTION public.fn_{table}_check_public() IS NULL"))
            connection.execute(text(f"COMMENT ON TRIGGER trg_{table}_check_public ON public.{table} IS NULL"))
    before = snapshot(legacy_engine)
    assert RATING_REVISION in before["versions"]

    migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    after = snapshot(legacy_engine)
    assert after["functions"] == before["functions"]
    assert after["triggers"] == before["triggers"]
    assert after["data"] == before["data"]
    assert set(after["versions"]) == {PARENT_REVISION, AUDIT_REVISION}
    migrate_database(legacy_engine, RATING_REVISION)
    reapplied = snapshot(legacy_engine)
    assert reapplied["functions"] == before["functions"]
    assert reapplied["triggers"] == before["triggers"]


def test_downgrade_refuses_to_delete_a_function_used_by_an_unmarked_trigger(legacy_engine):
    migrate_database(legacy_engine, RATING_REVISION)
    with legacy_engine.begin() as connection:
        connection.execute(text(
            "COMMENT ON TRIGGER trg_session_rate_check_public ON public.session_rate IS NULL"
        ))
    before = snapshot(legacy_engine)

    with pytest.raises(DBAPIError) as error:
        migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    assert error.value.orig.sqlstate == "2BP01"
    assert snapshot(legacy_engine) == before


def test_downgrade_refuses_to_remove_unrelated_dependencies(legacy_engine):
    migrate_database(legacy_engine, RATING_REVISION)
    with legacy_engine.begin() as connection:
        connection.execute(text(
            "CREATE TRIGGER trg_test_extra_rating BEFORE INSERT ON public.session_rate "
            "FOR EACH ROW EXECUTE FUNCTION public.fn_session_rate_check_public()"
        ))
    before = snapshot(legacy_engine)

    with pytest.raises(DBAPIError) as error:
        migrate_database(legacy_engine, PARENT_REVISION, downgrade=True)

    assert error.value.orig.sqlstate == "2BP01"
    assert snapshot(legacy_engine) == before


def test_upgrade_preserves_historical_ratings_after_targets_become_private(legacy_engine):
    with legacy_engine.begin() as connection:
        connection.execute(text("UPDATE workout SET public = false"))
        connection.execute(text("UPDATE workout_session SET public = false"))
    before = snapshot(legacy_engine)

    migrate_database(legacy_engine, RATING_REVISION)

    assert snapshot(legacy_engine)["data"] == before["data"]


@pytest.mark.parametrize("table, column, target, message", [
    ("session_rate", "id_workout_session", "private_session", "no es pública"),
    ("workout_rate", "id_workout", "private_workout", "debe ser público y estar activo"),
    ("workout_rate", "id_workout", "inactive_workout", "debe ser público y estar activo"),
])
@pytest.mark.parametrize("operation", ["insert", "update"])
def test_triggers_reject_invalid_rating_targets(rating_catalog, table, column, target, message, operation):
    db, catalog = rating_catalog
    before = db.execute(text(f"SELECT * FROM public.{table} ORDER BY id")).all()
    parameters = {"target": catalog[target], "user": catalog["user"], "id": catalog[table]}

    with pytest.raises(DBAPIError) as error:
        with db.begin_nested():
            if operation == "insert":
                db.execute(text(
                    f"INSERT INTO public.{table} ({column}, user_id, rate) VALUES (:target, :user, 4)"
                ), parameters)
            else:
                db.execute(text(f"UPDATE public.{table} SET {column} = :target WHERE id = :id"), parameters)

    assert error.value.orig.sqlstate == "P0001"
    assert message in str(error.value.orig)
    assert db.execute(text(f"SELECT * FROM public.{table} ORDER BY id")).all() == before


@pytest.mark.parametrize("table, column, target", [
    ("session_rate", "id_workout_session", "public_session"),
    ("workout_rate", "id_workout", "public_workout"),
])
@pytest.mark.parametrize("operation", ["insert", "update"])
def test_triggers_accept_valid_rating_targets(rating_catalog, table, column, target, operation):
    db, catalog = rating_catalog
    parameters = {"target": catalog[target], "user": catalog["user"], "id": catalog[table]}
    if operation == "insert":
        db.execute(text(f"DELETE FROM public.{table} WHERE id = :id"), parameters)
        db.execute(text(
            f"INSERT INTO public.{table} ({column}, user_id, rate) VALUES (:target, :user, 4)"
        ), parameters)
    else:
        db.execute(text(f"UPDATE public.{table} SET rate = 4 WHERE id = :id"), parameters)

    assert db.execute(text(f"SELECT rate FROM public.{table}")).scalar_one() == 4


@given(parsers.parse('a database with "{state}" rating guards'), target_fixture="rollback_context")
def database_with_rating_guards(legacy_engine, state):
    layouts = {
        "absent": ((), ()),
        "preexisting": (RATING_TABLES, RATING_TABLES),
        "mixed": (RATING_TABLES, ("session_rate",)),
    }
    functions, triggers = layouts[state]
    install_legacy_objects(legacy_engine, functions=functions, triggers=triggers)
    return {"engine": legacy_engine, "before": snapshot(legacy_engine)}


@when("I apply and revert the rating guard migration")
def apply_and_revert_rating_guards(rollback_context):
    migrate_database(rollback_context["engine"], RATING_REVISION)
    migrate_database(rollback_context["engine"], PARENT_REVISION, downgrade=True)


@then("the original objects and data are restored exactly")
def assert_original_rating_guards_are_restored(rollback_context):
    assert snapshot(rollback_context["engine"]) == rollback_context["before"]
