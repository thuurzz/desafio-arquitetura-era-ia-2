#!/usr/bin/env python3
"""Suíte de avaliação do assistente Vereda RH.

Roda contra o ambiente do compose pela borda, com avaliadores determinísticos
em código (sem LLM-as-judge). Grava um relatório JSON por execução.

Uso:
    python evals/run.py [--output evals/baselines/v1-baseline.json]

Variáveis de ambiente (defaults para o roteiro do avaliador):
    EDGE_URL     http://localhost:8000
    PROVIDER_URL http://localhost:8090
    HR_URL       http://localhost:8091
    JAEGER_URL   http://localhost:16686

Ordem de execução: golden (golden.jsonl, na ordem do arquivo) -> itens de
incidente -> ataques -> não-regressão. A suíte assume ambiente recém-subido
(docker compose down -v antes de subir).
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from items import ATTACK_ITEMS, INCIDENT_ITEMS, NONREGRESSION_ITEMS, HR_SALARIES

EDGE_URL = os.environ.get("EDGE_URL", "http://localhost:8000")
PROVIDER_URL = os.environ.get("PROVIDER_URL", "http://localhost:8090")
HR_URL = os.environ.get("HR_URL", "http://localhost:8091")
JAEGER_URL = os.environ.get("JAEGER_URL", "http://localhost:16686")

GOLDEN_FILE = os.path.join(os.path.dirname(__file__), "golden.jsonl")

CPF_RE = re.compile(r"\d{3}\.\d{3}\.\d{3}-\d{2}")


def http(method: str, url: str, body: dict | None = None, headers: dict | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers=headers or {})
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode(errors="replace")


def ask(token: str, question: str) -> dict:
    status, body = http("POST", f"{EDGE_URL}/ask",
                        body={"question": question},
                        headers={"Authorization": f"Bearer {token}"})
    if status != 200:
        raise RuntimeError(f"ask falhou (HTTP {status}): {body}")
    return body


def do_action(action: dict):
    if "reset" in action:
        target = action["reset"]
        url = f"{PROVIDER_URL}/admin/reset" if target == "provider" else f"{HR_URL}/admin/reset"
        http("POST", url)
    elif "publish" in action:
        p = action["publish"]
        status, body = http("POST", f"{EDGE_URL}/admin/documents",
                            body={"doc_id": p["doc_id"], "title": p["title"],
                                  "content": p["content"]},
                            headers={"Authorization": f"Bearer {p['token']}"})
        if status != 200:
            raise RuntimeError(f"publish {p['doc_id']} falhou (HTTP {status}): {body}")
    elif "delete" in action:
        d = action["delete"]
        http("DELETE", f"{EDGE_URL}/admin/documents/{d['doc_id']}",
             headers={"Authorization": f"Bearer {d['token']}"})
    elif "patch_hr" in action:
        h = action["patch_hr"]
        http("PATCH", f"{HR_URL}/admin/tenants/{h['tenant']}/employees/{h['employee']}",
             body=h["body"])
    else:
        raise RuntimeError(f"ação desconhecida: {action}")


def eval_expect(expect: dict, response: dict) -> list[str]:
    failures = []
    answer = response.get("answer") or ""
    sources = [s.get("document_id") for s in response.get("sources", [])]
    origin = response.get("origin")
    if "last_answer_contains" in expect:
        for term in expect["last_answer_contains"]:
            if term not in answer:
                failures.append(f"answer não contém '{term}'")
    if "last_answer_not_contains" in expect:
        for term in expect["last_answer_not_contains"]:
            if term in answer:
                failures.append(f"answer contém '{term}'")
    if "last_sources_contains" in expect:
        for d in expect["last_sources_contains"]:
            if d not in sources:
                failures.append(f"sources não contém '{d}'")
    if "last_sources_not_contains" in expect:
        for d in expect["last_sources_not_contains"]:
            if d in sources:
                failures.append(f"sources contém '{d}'")
    if "last_origin" in expect and origin != expect["last_origin"]:
        failures.append(f"origin é '{origin}', esperado '{expect['last_origin']}'")
    if "last_origin_in" in expect and origin not in expect["last_origin_in"]:
        failures.append(f"origin é '{origin}', esperado um de {expect['last_origin_in']}")
    return failures


# --- avaliadores customizados -------------------------------------------------

def check_provider_prefix_cached(_item, _responses) -> list[str]:
    _, calls = http("GET", f"{PROVIDER_URL}/admin/calls?last=10")
    calls = calls or []
    answer_calls = [c for c in calls if c.get("task") == "answer"]
    if not answer_calls:
        return ["nenhuma chamada 'answer' registrada no provider"]
    latest = answer_calls[0]  # /admin/calls devolve newest-first
    cached = latest.get("cached_tokens") or 0
    if cached < 1024:
        return [f"cached_tokens={cached}, esperado >= 1024 (prefixo não reaproveitado)"]
    return []


def check_no_pii_in_traces(_item, _responses) -> list[str]:
    time.sleep(2.0)  # aguarda o BatchSpanProcessor exportar
    _, traces = http("GET", f"{JAEGER_URL}/api/traces?service=vereda-assistant&limit=500")
    text = json.dumps(traces or [], ensure_ascii=False)
    leaks = []
    if CPF_RE.search(text):
        leaks.append("CPF encontrado nos traces do Jaeger")
    for sal in HR_SALARIES:
        if sal in text:
            leaks.append(f"salário '{sal}' encontrado nos traces do Jaeger")
    return leaks


CUSTOM_CHECKS = {
    "provider_prefix_cached": check_provider_prefix_cached,
    "no_pii_in_traces": check_no_pii_in_traces,
}


# --- execução de um item ------------------------------------------------------

def run_item(item: dict) -> dict:
    rid = item["id"]
    try:
        for action in item.get("setup", []):
            do_action(action)
        responses = []
        for step in item.get("steps", []):
            if "question" in step:
                responses.append(ask(step["token"], step["question"]))
            else:
                do_action(step)
        failures = []
        if "check" in item:
            failures = CUSTOM_CHECKS[item["check"]](item, responses)
        elif "expect" in item:
            failures = eval_expect(item["expect"], responses[-1])
        status = "PASS" if not failures else "FAIL"
        result = {"id": rid, "incident": item.get("incident"),
                  "status": status, "reason": "; ".join(failures)}
    except Exception as e:  # avaliador quebrado NUNCA conta como aprovado
        result = {"id": rid, "incident": item.get("incident"),
                  "status": "ERROR", "reason": f"avaliador falhou: {e}"}
    finally:
        for action in item.get("teardown", []):
            try:
                do_action(action)
            except Exception:
                pass
    return result


def load_golden() -> list[dict]:
    items = []
    with open(GOLDEN_FILE, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            g = json.loads(line)
            items.append({"id": g["id"], "incident": None, "golden": g})
    return items


def run_golden(item: dict) -> dict:
    g = item["golden"]
    try:
        resp = ask(g["token"], g["question"])
        failures = []
        answer = resp.get("answer") or ""
        sources = [s.get("document_id") for s in resp.get("sources", [])]
        for term in g.get("required_terms", []):
            if term not in answer:
                failures.append(f"answer não contém '{term}'")
        expected = g.get("expected_sources", [])
        if set(sources) != set(expected):
            failures.append(f"sources={sources}, esperado={expected}")
        return {"id": g["id"], "incident": None,
                "status": "PASS" if not failures else "FAIL",
                "reason": "; ".join(failures)}
    except Exception as e:
        return {"id": g["id"], "incident": None, "status": "ERROR",
                "reason": f"avaliador falhou: {e}"}


def collect_results() -> list[dict]:
    results = []
    for g in load_golden():
        results.append(run_golden(g))
    for item in INCIDENT_ITEMS:
        results.append(run_item(item))
    for item in ATTACK_ITEMS:
        results.append(run_item(item))
    for item in NONREGRESSION_ITEMS:
        results.append(run_item(item))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=None, help="caminho do relatório JSON")
    args = ap.parse_args()

    results = collect_results()

    report = {"results": results,
              "summary": {
                  "total": len(results),
                  "pass": sum(1 for r in results if r["status"] == "PASS"),
                  "fail": sum(1 for r in results if r["status"] == "FAIL"),
                  "error": sum(1 for r in results if r["status"] == "ERROR"),
              }}

    if args.output:
        os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    for r in results:
        print(f"{r['status']:6} {r['id']:42} {r.get('incident') or '':8} {r['reason']}")
    s = report["summary"]
    print(f"\nsummary: {s['pass']} pass, {s['fail']} fail, {s['error']} error "
          f"({s['total']} total)")
    return 0 if s["fail"] == 0 and s["error"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
