import re

from alembic import op
import sqlalchemy as sa


revision = "7b2d9e4a6c81"
down_revision = "1cd13e65858c"
branch_labels = None
depends_on = None

CREATED_BY_MIGRATION = f"alembic:{revision}:created"

RATING_TRIGGERS = (
    {
        "table": "session_rate",
        "function": "fn_session_rate_check_public",
        "trigger": "trg_session_rate_check_public",
        "body": """
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM workout_session
                               WHERE id = NEW.id_workout_session AND public) THEN
                    RAISE EXCEPTION 'La sesión % no es pública y no se puede valorar', NEW.id_workout_session;
                END IF;
                RETURN NEW;
            END;
        """,
    },
    {
        "table": "workout_rate",
        "function": "fn_workout_rate_check_public",
        "trigger": "trg_workout_rate_check_public",
        "body": """
            BEGIN
                IF NOT EXISTS (SELECT 1 FROM workout
                               WHERE id = NEW.id_workout AND public AND state) THEN
                    RAISE EXCEPTION 'El ejercicio % debe ser público y estar activo para valorarlo', NEW.id_workout;
                END IF;
                RETURN NEW;
            END;
        """,
    },
)


def _body_tokens(body: str) -> list[str]:
    return re.findall(r"'(?:[^']|'')*'|[A-Za-z_][A-Za-z_0-9]*|\d+|[^\s]", body)


def _validate_function(bind, specification):
    function = bind.execute(sa.text("""
        SELECT p.oid, p.prosrc, p.prokind, p.proretset, p.prosecdef,
               p.proisstrict, p.provolatile, p.proconfig, p.proleakproof,
               p.prorettype = 'pg_catalog.trigger'::regtype AS returns_trigger,
               l.lanname
        FROM pg_proc p
        JOIN pg_namespace n ON n.oid = p.pronamespace
        JOIN pg_language l ON l.oid = p.prolang
        WHERE n.nspname = 'public' AND p.proname = :function_name AND p.pronargs = 0
    """), {"function_name": specification["function"]}).mappings().first()
    if function is None:
        return None
    if (
        function["prokind"] != "f"
        or not function["returns_trigger"]
        or function["lanname"] != "plpgsql"
        or function["proretset"]
        or function["prosecdef"]
        or function["proisstrict"]
        or function["proleakproof"]
        or function["provolatile"] != "v"
        or function["proconfig"]
        or _body_tokens(function["prosrc"]) != _body_tokens(specification["body"])
    ):
        raise RuntimeError(f"The existing public.{specification['function']} function is incompatible")
    return function["oid"]


def _validate_trigger(bind, specification, function_oid) -> bool:
    trigger = bind.execute(sa.text("""
        SELECT t.tgfoid, t.tgtype, t.tgenabled, t.tgnargs, t.tgisinternal,
               t.tgattr::text AS update_columns, t.tgqual IS NULL AS unconditional
        FROM pg_trigger t
        JOIN pg_class c ON c.oid = t.tgrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        WHERE n.nspname = 'public' AND c.relname = :table_name AND t.tgname = :trigger_name
    """), {"table_name": specification["table"], "trigger_name": specification["trigger"]}).mappings().first()
    if trigger is None:
        return False
    if (
        function_oid is None
        or trigger["tgfoid"] != function_oid
        or trigger["tgtype"] != 23
        or trigger["tgenabled"] not in {"O", "A"}
        or trigger["tgnargs"] != 0
        or trigger["tgisinternal"]
        or trigger["update_columns"]
        or not trigger["unconditional"]
    ):
        raise RuntimeError(f"The existing {specification['trigger']} trigger is incompatible")
    return True


def upgrade() -> None:
    bind = op.get_bind()
    existing_objects = []
    for specification in RATING_TRIGGERS:
        function_oid = _validate_function(bind, specification)
        trigger_exists = _validate_trigger(bind, specification, function_oid)
        existing_objects.append((specification, function_oid, trigger_exists))

    for specification, function_oid, trigger_exists in existing_objects:
        if function_oid is None:
            op.execute(sa.text(
                f"CREATE FUNCTION public.{specification['function']}() RETURNS trigger "
                f"LANGUAGE plpgsql AS $rating_visibility$ {specification['body']} $rating_visibility$"
            ))
            op.execute(sa.text(
                f"COMMENT ON FUNCTION public.{specification['function']}() "
                f"IS '{CREATED_BY_MIGRATION}'"
            ))
        if not trigger_exists:
            op.execute(sa.text(
                f"CREATE TRIGGER {specification['trigger']} BEFORE INSERT OR UPDATE "
                f"ON public.{specification['table']} FOR EACH ROW "
                f"EXECUTE FUNCTION public.{specification['function']}()"
            ))
            op.execute(sa.text(
                f"COMMENT ON TRIGGER {specification['trigger']} ON public.{specification['table']} "
                f"IS '{CREATED_BY_MIGRATION}'"
            ))


def downgrade() -> None:
    bind = op.get_bind()
    for specification in RATING_TRIGGERS:
        trigger_owned = bind.execute(sa.text("""
            SELECT obj_description(t.oid, 'pg_trigger') = :ownership_marker
            FROM pg_trigger t
            JOIN pg_class c ON c.oid = t.tgrelid
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'public' AND c.relname = :table_name AND t.tgname = :trigger_name
        """), {
            "ownership_marker": CREATED_BY_MIGRATION,
            "table_name": specification["table"],
            "trigger_name": specification["trigger"],
        }).scalar_one_or_none()
        if trigger_owned:
            op.execute(sa.text(
                f"DROP TRIGGER IF EXISTS {specification['trigger']} ON public.{specification['table']}"
            ))
    for specification in RATING_TRIGGERS:
        function_owned = bind.execute(sa.text("""
            SELECT obj_description(p.oid, 'pg_proc') = :ownership_marker
            FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'public' AND p.proname = :function_name AND p.pronargs = 0
        """), {
            "ownership_marker": CREATED_BY_MIGRATION,
            "function_name": specification["function"],
        }).scalar_one_or_none()
        if function_owned:
            op.execute(sa.text(f"DROP FUNCTION IF EXISTS public.{specification['function']}()"))
