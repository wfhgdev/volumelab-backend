import csv
import io
import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterable

from openpyxl import Workbook
from openpyxl.styles import Font

from app.schemas.workout_session_schema import ExportFormatEnum
from app.schemas.workout_set_schema import WorkoutSetExerciseType


_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_INVALID_XML_CHARACTERS = re.compile(
    r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]"
)
_VOLUME_UNITS = {
    WorkoutSetExerciseType.DINAMICO: "kg·rep",
    WorkoutSetExerciseType.ISOMETRICO: "kg·s",
}


@dataclass(frozen=True)
class SessionExportMetadata:
    session_id: int
    user_id: int
    user_name: str
    title: str | None
    session_date: date
    status: str
    public: bool
    current_bodyweight_kg: Decimal | None
    observation: str | None
    mesocycle_name: str | None
    week_order: int | None
    created_at: datetime
    closed_at: datetime | None


@dataclass(frozen=True)
class SessionExportSetItem:
    exercise_order: int
    exercise_name: str | None
    exercise_type: str
    set_number: int
    added_weight_kg: Decimal | None
    effective_weight_kg: Decimal | None
    reps: int | None
    duration_second: int | None
    rir: int | None
    one_rm_kg: Decimal | None
    one_rm_percentage: Decimal | None
    volume_load: Decimal | None
    completed: bool
    note: str | None


def sanitize_spreadsheet_text(value: str | None) -> str:
    """Evita que cadenas iniciadas con caracteres especiales se evalúen como fórmulas."""
    if value is None:
        return ""
    if value.startswith(_FORMULA_PREFIXES):
        return f"'{value}"
    return value


def _decimal_to_float(value: Decimal | None) -> float | None:
    return float(value) if value is not None else None


def sanitize_xlsx_text(value: str | None) -> str:
    clean_value = _INVALID_XML_CHARACTERS.sub("", value) if value is not None else None
    return sanitize_spreadsheet_text(clean_value)


def _decimal_to_str(value: Decimal | None) -> str:
    return str(value) if value is not None else ""


def _adjust_column_widths(worksheet: Any) -> None:
    for column_cells in worksheet.columns:
        max_length = 0
        column_letter = column_cells[0].column_letter
        for cell in column_cells:
            cell_value = "" if cell.value is None else str(cell.value)
            if len(cell_value) > max_length:
                max_length = len(cell_value)
        worksheet.column_dimensions[column_letter].width = min(max(max_length + 3, 10), 45)


def _write_bold_header(worksheet: Any, headers: Iterable[str]) -> None:
    header_list = list(headers)
    worksheet.append(header_list)
    bold_font = Font(bold=True)
    for col_idx in range(1, len(header_list) + 1):
        worksheet.cell(row=1, column=col_idx).font = bold_font


def build_session_csv(
    metadata: SessionExportMetadata,
    sets: list[SessionExportSetItem],
) -> bytes:
    """Genera el contenido CSV (UTF-8 con BOM) de una sesión y sus series."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "session_id",
            "session_date",
            "session_title",
            "session_status",
            "current_bodyweight_kg",
            "exercise_order",
            "exercise_name",
            "exercise_type",
            "set_number",
            "added_weight_kg",
            "effective_weight_kg",
            "reps",
            "duration_second",
            "rir",
            "one_rm_kg",
            "one_rm_percentage",
            "volume_load",
            "completed",
            "note",
            "volume_unit",
        ]
    )

    safe_title = sanitize_spreadsheet_text(metadata.title)
    session_date_str = metadata.session_date.isoformat()
    bodyweight_str = _decimal_to_str(metadata.current_bodyweight_kg)

    for item in sets:
        writer.writerow(
            [
                metadata.session_id,
                session_date_str,
                safe_title,
                metadata.status,
                bodyweight_str,
                item.exercise_order,
                sanitize_spreadsheet_text(item.exercise_name),
                item.exercise_type,
                item.set_number,
                _decimal_to_str(item.added_weight_kg),
                _decimal_to_str(item.effective_weight_kg),
                "" if item.reps is None else item.reps,
                "" if item.duration_second is None else item.duration_second,
                "" if item.rir is None else item.rir,
                _decimal_to_str(item.one_rm_kg),
                _decimal_to_str(item.one_rm_percentage),
                _decimal_to_str(item.volume_load),
                item.completed,
                sanitize_spreadsheet_text(item.note),
                _VOLUME_UNITS[item.exercise_type],
            ]
        )

    return buffer.getvalue().encode("utf-8-sig")


def build_session_xlsx(
    metadata: SessionExportMetadata,
    sets: list[SessionExportSetItem],
) -> bytes:
    """Genera un libro Excel (.xlsx) con hojas 'Resumen' y 'Series'."""
    workbook = Workbook()

    summary_ws = workbook.active
    summary_ws.title = "Resumen"
    _write_bold_header(summary_ws, ["Campo", "Valor"])

    total_sets = len(sets)
    completed_sets = sum(1 for item in sets if item.completed)
    dynamic_volume = sum(
        (
            item.volume_load
            for item in sets
            if item.exercise_type == WorkoutSetExerciseType.DINAMICO
            and item.volume_load is not None
        ),
        Decimal("0"),
    )
    isometric_volume = sum(
        (
            item.volume_load
            for item in sets
            if item.exercise_type == WorkoutSetExerciseType.ISOMETRICO
            and item.volume_load is not None
        ),
        Decimal("0"),
    )

    summary_rows: list[tuple[str, Any]] = [
        ("ID Sesión", metadata.session_id),
        ("Usuario", sanitize_xlsx_text(metadata.user_name)),
        ("Título", sanitize_xlsx_text(metadata.title)),
        ("Fecha", metadata.session_date.isoformat()),
        ("Estado", metadata.status),
        ("Pública", "Sí" if metadata.public else "No"),
        ("Peso corporal (kg)", _decimal_to_float(metadata.current_bodyweight_kg)),
        ("Mesociclo", sanitize_xlsx_text(metadata.mesocycle_name)),
        ("Semana", metadata.week_order),
        ("Observación", sanitize_xlsx_text(metadata.observation)),
        ("Creada", metadata.created_at.isoformat(sep=" ", timespec="seconds")),
        (
            "Cerrada",
            metadata.closed_at.isoformat(sep=" ", timespec="seconds")
            if metadata.closed_at is not None
            else "",
        ),
        ("Total series", total_sets),
        ("Series completadas", completed_sets),
        ("Dynamic volume (kg·rep)", float(dynamic_volume)),
        ("Isometric volume (kg·s)", float(isometric_volume)),
    ]
    for label, value in summary_rows:
        summary_ws.append([label, value])
    _adjust_column_widths(summary_ws)

    sets_ws = workbook.create_sheet(title="Series")
    headers = [
        "Orden ejercicio",
        "Ejercicio",
        "Tipo",
        "Serie",
        "Lastre / peso añadido (kg)",
        "Peso efectivo (kg)",
        "Repeticiones",
        "Duración (s)",
        "RIR",
        "1RM estimado (kg)",
        "% 1RM",
        "Volume",
        "Completada",
        "Nota",
        "Volume unit",
    ]
    _write_bold_header(sets_ws, headers)

    for item in sets:
        sets_ws.append(
            [
                item.exercise_order,
                sanitize_xlsx_text(item.exercise_name),
                item.exercise_type,
                item.set_number,
                _decimal_to_float(item.added_weight_kg),
                _decimal_to_float(item.effective_weight_kg),
                item.reps,
                item.duration_second,
                item.rir,
                _decimal_to_float(item.one_rm_kg),
                _decimal_to_float(item.one_rm_percentage),
                _decimal_to_float(item.volume_load),
                item.completed,
                sanitize_xlsx_text(item.note),
                _VOLUME_UNITS[item.exercise_type],
            ]
        )

    sets_ws.freeze_panes = "A2"
    sets_ws.auto_filter.ref = f"A1:O{max(len(sets) + 1, 1)}"
    _adjust_column_widths(sets_ws)

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def generate_session_export(
    export_format: ExportFormatEnum,
    metadata: SessionExportMetadata,
    sets: list[SessionExportSetItem],
) -> tuple[bytes, str, str]:
    """Construye el archivo exportado y devuelve (bytes, media_type, filename)."""
    date_slug = metadata.session_date.isoformat()
    if export_format == ExportFormatEnum.CSV:
        content = build_session_csv(metadata, sets)
        return (
            content,
            "text/csv; charset=utf-8",
            f"session_{metadata.session_id}_{date_slug}.csv",
        )

    content = build_session_xlsx(metadata, sets)
    return (
        content,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        f"session_{metadata.session_id}_{date_slug}.xlsx",
    )
