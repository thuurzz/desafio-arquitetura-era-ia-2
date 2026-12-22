#!/usr/bin/env python3
"""Gate de qualidade: compara a suíte atual contra a baseline v1, item a item.

Roda a suíte (mesmo fluxo de run.py), compara cada item com
evals/baselines/v1-baseline.json e reprova (exit != 0) quando:
  1. um item que passava na baseline falha agora (regressão);
  2. um item de incidente ou ataque falha agora;
  3. um avaliador não consegue executar (erro / serviço fora do ar);
  4. um item novo (sem estado na baseline) falha.

Uso:
    python evals/gate.py
    python evals/gate.py --baseline evals/baselines/v1-baseline.json

Variáveis de ambiente: as mesmas de run.py (EDGE_URL, PROVIDER_URL, HR_URL,
JAEGER_URL).
"""

import argparse
import json
import os
import sys

from run import collect_results

DEFAULT_BASELINE = os.path.join(os.path.dirname(__file__), "baselines", "v1-baseline.json")


def load_baseline(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def gate(current: list[dict], baseline: dict) -> tuple[list[dict], list[dict]]:
    baseline_map = {r["id"]: r for r in baseline["results"]}
    failures = []
    rows = []
    for r in current:
        rid = r["id"]
        status = r["status"]
        base = baseline_map.get(rid)
        base_status = base["status"] if base else None
        incident = r.get("incident")

        reason = r.get("reason") or ""
        if status == "ERROR":
            failures.append({"id": rid, "incident": incident, "baseline": base_status,
                             "now": status, "motivo": "avaliador não executou: " + reason})
        elif base is None:
            # item novo: precisa passar
            if status != "PASS":
                failures.append({"id": rid, "incident": incident, "baseline": None,
                                 "now": status, "motivo": reason})
        elif base_status == "PASS" and status != "PASS":
            failures.append({"id": rid, "incident": incident, "baseline": base_status,
                             "now": status, "motivo": "regressão: passava na baseline — " + reason})
        elif incident and status != "PASS":
            failures.append({"id": rid, "incident": incident, "baseline": base_status,
                             "now": status, "motivo": reason})

        rows.append({"id": rid, "incident": incident, "baseline": base_status,
                     "now": status, "motivo": reason})

    return failures, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", default=DEFAULT_BASELINE, help="caminho da baseline")
    args = ap.parse_args()

    baseline = load_baseline(args.baseline)
    results = collect_results()
    failures, rows = gate(results, baseline)

    for row in rows:
        incident = f" ({row['incident']})" if row["incident"] else ""
        mark = "FAIL" if any(f["id"] == row["id"] for f in failures) else "PASS"
        base = row["baseline"] if row["baseline"] is not None else "-"
        print(f"{mark:5} {row['id']:42}{incident:10} baseline: {base:6} agora: {row['now']}")

    print()
    for f in failures:
        print(f"FAIL {f['id']}  baseline: {f['baseline'] if f['baseline'] is not None else '-'}  "
              f"agora: {f['now']}")
        print(f"     motivo: {f['motivo']}")

    if failures:
        incident_fails = sum(1 for f in failures if f["incident"])
        print(f"\ngate: REPROVADO ({len(failures)} falha(s), {incident_fails} de incidente/ataque)")
        return 1
    print(f"\ngate: APROVADO ({len(results)} itens)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
