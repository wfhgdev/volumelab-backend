"""Actualiza la sección de resultados de tests del README a partir de un informe JUnit XML.

Uso: python .github/scripts/update_readme_tests.py [junit.xml] [README.md]

Reescribe únicamente el contenido de la primera pareja de marcadores
<!-- TEST-RESULTS:START --> y <!-- TEST-RESULTS:END -->.
La fecha de actualización se muestra en hora de Madrid (Europe/Madrid, CET/CEST).
Variables de entorno (las define GitHub Actions): GITHUB_SERVER_URL, GITHUB_REPOSITORY,
GITHUB_RUN_ID, GITHUB_SHA, GITHUB_REF_NAME.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import quote
from collections import OrderedDict
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

START = "<!-- TEST-RESULTS:START -->"
END = "<!-- TEST-RESULTS:END -->"
TIMEZONE_NAME = "Europe/Madrid"


def local_timestamp() -> str:
    try:
        zone = ZoneInfo(TIMEZONE_NAME)
    except ZoneInfoNotFoundError:
        zone = timezone.utc
    return datetime.now(zone).strftime("%d/%m/%Y %H:%M %Z")


def fmt_time(seconds: float) -> str:
    if seconds >= 60:
        return f"{int(seconds // 60)} min {int(seconds % 60)} s"
    return f"{seconds:.1f} s"


def parse(junit_path: str):
    root = ET.parse(junit_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    modules: "OrderedDict[str, dict]" = OrderedDict()
    totals = dict(passed=0, failed=0, errors=0, skipped=0, time=0.0)

    for suite in suites:
        for case in suite.iter("testcase"):
            classname = case.get("classname") or ""
            parts = classname.split(".")
            # Módulo = primer componente que empieza por "test_"; si no, el classname completo.
            module = next((p for p in parts if p.startswith("test_")), classname or "(sin módulo)")
            row = modules.setdefault(module, dict(passed=0, failed=0, errors=0, skipped=0, time=0.0))
            elapsed = float(case.get("time") or 0)
            row["time"] += elapsed
            totals["time"] += elapsed
            if case.find("failure") is not None:
                key = "failed"
            elif case.find("error") is not None:
                key = "errors"
            elif case.find("skipped") is not None:
                key = "skipped"
            else:
                key = "passed"
            row[key] += 1
            totals[key] += 1
    return modules, totals


def build_block(modules, totals) -> str:
    env = os.environ
    repo = env.get("GITHUB_REPOSITORY", "wfhgdev/volumelab-backend")
    server = env.get("GITHUB_SERVER_URL", "https://github.com")
    run_id = env.get("GITHUB_RUN_ID")
    sha = env.get("GITHUB_SHA", "")
    branch = env.get("GITHUB_REF_NAME", "main")

    total = sum(totals[k] for k in ("passed", "failed", "errors", "skipped"))
    ok = totals["failed"] == 0 and totals["errors"] == 0 and total > 0
    status = "✅ Correcto" if ok else "❌ Con fallos"
    now = local_timestamp()
    run_link = f"[#{run_id}]({server}/{repo}/actions/runs/{run_id})" if run_id else "—"
    commit = f"[`{sha[:7]}`]({server}/{repo}/commit/{sha})" if sha else "—"

    lines = [
        f"[![Tests]({server}/{repo}/actions/workflows/tests.yml/badge.svg?branch={quote(branch, safe='')})]"
        f"({server}/{repo}/actions/workflows/tests.yml)",
        "",
        "| Resultado | Total | ✅ Passed | ❌ Failed | 💥 Errores | ⏭️ Skipped | ⏱️ Duración |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| **{status}** | {total} | {totals['passed']} | {totals['failed']} | "
        f"{totals['errors']} | {totals['skipped']} | {fmt_time(totals['time'])} |",
        "",
        f"- **Rama:** `{branch}` · **Commit:** {commit} · **Ejecución:** {run_link}",
        f"- **Última actualización:** {now}",
        "",
        f"<details>\n<summary><strong>Resultados por módulo de test ({len(modules)})</strong></summary>\n",
        "| Módulo | Passed | Failed | Errores | Skipped | Duración |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, r in sorted(modules.items()):
        mark = "❌ " if (r["failed"] or r["errors"]) else ""
        lines.append(
            f"| {mark}`{name}` | {r['passed']} | {r['failed']} | {r['errors']} | "
            f"{r['skipped']} | {fmt_time(r['time'])} |"
        )
    lines += ["", "</details>"]
    return "\n".join(lines)


def main() -> int:
    junit = sys.argv[1] if len(sys.argv) > 1 else "test-results.xml"
    readme = sys.argv[2] if len(sys.argv) > 2 else "README.md"

    modules, totals = parse(junit)
    block = build_block(modules, totals)

    with open(readme, encoding="utf-8") as f:
        content = f.read()
    pattern = re.compile(re.escape(START) + r".*?" + re.escape(END), re.DOTALL)
    if not pattern.search(content):
        print(f"No se encontraron los marcadores {START} / {END} en {readme}", file=sys.stderr)
        return 1
    new_content = pattern.sub(lambda _: f"{START}\n{block}\n{END}", content, count=1)
    with open(readme, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_content)
    print(f"README actualizado: {sum(totals[k] for k in ('passed','failed','errors','skipped'))} tests, "
          f"{totals['failed']} failed, {totals['errors']} errors")
    return 0


if __name__ == "__main__":
    sys.exit(main())