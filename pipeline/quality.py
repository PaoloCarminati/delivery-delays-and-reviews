"""Step 3 - Quality: apply the rules written in quality_rules.yaml."""


class QualityError(Exception):
    """At least one rule is broken beyond what is accepted."""


def check_rules(con, rules):
    """Return one row per rule: (rule, level, problems, % of rows, accepted %, result)."""
    report = []
    for rule in rules:
        problems = con.execute(rule["query"]).fetchone()[0]
        rows = con.execute(f"SELECT count(*) FROM {rule['table']}").fetchone()[0]
        share = 100 * problems / rows if rows else 100.0  # an empty table is always a problem
        accepted = rule.get("tolerance_pct", 0)
        if share > accepted:
            result = "failed"
        elif problems:
            result = "accepted"
        else:
            result = "passed"
        report.append((rule["name"], rule["level"], problems, round(share, 3), accepted, result))
    return report


def enforce(report):
    """Stop the pipeline if any rule failed."""
    failed = [f"{name}: {problems} problems" for name, _, problems, _, _, result in report if result == "failed"]
    if failed:
        raise QualityError("; ".join(failed))
