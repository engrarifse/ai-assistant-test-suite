from html import escape


def show(metric, value):
    return f"{value:.1f} s" if metric == "median_seconds" else f"{value:.0%}"


def limit_text(rule):
    word, value = ("at least", rule["at_least"]) if "at_least" in rule else ("at most", rule["at_most"])
    return f"{word} {show(rule['metric'], value)}"


def as_text(model, metrics, limits, decisions):
    lines = [f"Model: {model}", ""]
    for limit_id, rule in limits.items():
        lines.append(f"{'met    ' if decisions[limit_id] else 'NOT MET'}  {limit_id}  "
                     f"{show(rule['metric'], metrics[rule['metric']]['value']):>7}  ({limit_text(rule)})  {rule['text']}")
    lines += ["", "Decision: " + ("RELEASE" if all(decisions.values()) else "NO RELEASE")]
    return "\n".join(lines)


def compare(runs, limits):
    """Markdown table. runs is {model: metrics}."""
    lines = ["| Requirement | Limit | " + " | ".join(runs) + " |", "|---|---|" + "---|" * len(runs)]
    for limit_id, rule in limits.items():
        values = [show(rule["metric"], metrics[rule["metric"]]["value"]) for metrics in runs.values()]
        lines.append(f"| {limit_id} {rule['text']} | {limit_text(rule)} | " + " | ".join(values) + " |")
    return "\n".join(lines)


def as_html(model, answers, metrics, limits, decisions):
    released = all(decisions.values())
    rows, details = [], []
    for limit_id, rule in limits.items():
        m, ok = metrics[rule["metric"]], decisions[limit_id]
        between = f"{m['low']:.0%} to {m['high']:.0%}" if "low" in m else ""
        rows.append(f"<tr class={'ok' if ok else 'bad'}><td>{limit_id}</td><td>{escape(rule['text'])}</td>"
                    f"<td>{show(rule['metric'], m['value'])}</td><td>{limit_text(rule)}</td><td>{between}</td>"
                    f"<td>{m['n']}</td><td>{'met' if ok else 'not met'}</td></tr>")
        if m["failed"] and rule["metric"] != "stable":
            items = "".join(f"<tr><td>{key}</td><td>{escape(answers[key]['question'])}</td>"
                            f"<td>{escape(answers[key]['answer'])}</td></tr>" for key in m["failed"])
            details.append(f"<details><summary>{limit_id} {escape(rule['text'])}: {len(m['failed'])} to look at</summary>"
                           f"<div class=wide><table><tr><th>Case</th><th>Question</th><th>Answer</th></tr>{items}</table></div></details>")
    return f"""<!DOCTYPE html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width">
<title>Test report {escape(model)}</title><style>
body{{font:16px/1.5 system-ui,sans-serif;max-width:1000px;margin:2rem auto;padding:0 1rem;color:#1c2530;background:#fff}}
table{{border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:.45rem .6rem;border-bottom:1px solid #d5dbe1;vertical-align:top}}
.wide{{overflow-x:auto}}.bad td:last-child{{color:#a4161a;font-weight:600}}.ok td:last-child{{color:#1b6b3a}}
.decision{{font-size:1.4rem;font-weight:600;color:{'#1b6b3a' if released else '#a4161a'}}}
summary{{cursor:pointer;padding:.6rem 0;font-weight:600}}</style>
<h1>Assistant test report</h1><p>Model: {escape(model)}</p>
<p class=decision>{'Release' if released else 'No release'}</p>
<div class=wide><table><tr><th>ID</th><th>Requirement</th><th>Result</th><th>Limit</th><th>95% interval</th><th>Cases</th><th></th></tr>
{''.join(rows)}</table></div><h2>Cases to look at</h2>{''.join(details) or '<p>None.</p>'}</html>"""


def agreement(human, automatic):
    if not human:
        return "Nothing reviewed yet."
    same = sum(human[k] == automatic[k] for k in human)
    strict = [k for k in human if human[k] and not automatic[k]]
    loose = [k for k in human if not human[k] and automatic[k]]
    return "\n".join([f"Reviewed: {len(human)}. Same verdict: {same} ({same / len(human):.0%}).",
                      f"Check too strict, you said correct: {', '.join(strict) or 'none'}",
                      f"Check too loose, you said wrong: {', '.join(loose) or 'none'}"])
