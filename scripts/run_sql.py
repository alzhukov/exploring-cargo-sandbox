"""Run every statement of a .sql file against cargo.duckdb, print the results
and save each one as CSV in results/<sql file name>/.

Usage: python scripts/run_sql.py sql/10_sanity_checks.sql [sql/20_analysis.sql ...]
No DuckDB CLI needed. Statements are split on ';' at the end of a line,
and each result is named after the first comment line above it.
"""
from pathlib import Path
import re
import sys
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "cargo.duckdb"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "result"


def main(paths: list[str]) -> None:
    con = duckdb.connect(str(DB), read_only=True)
    for path in map(Path, paths):
        out_dir = ROOT / "results" / path.stem
        out_dir.mkdir(parents=True, exist_ok=True)
        statements = re.split(r";[ \t]*(?:\n|$)", path.read_text())
        n = 0
        for stmt in statements:
            lines = stmt.splitlines()
            body = "\n".join(l for l in lines if not l.strip().startswith("--")).strip()
            if not body:
                continue
            n += 1
            # first comment directly attached to the query, else the first one in the block
            comments = [l.strip("- ").strip() for l in lines if l.strip().startswith("--")]
            title = comments[-1] if comments else f"query {n}"
            title = next((c for c in comments if re.match(r"^([A-Z]|\d+)\.", c)), title)
            df = con.sql(body).df()
            print(f"\n# {path.name} - {title}\n{df.to_string(max_rows=200)}")
            df.to_csv(out_dir / f"{n:02d}_{slug(title)}.csv", index=False)
        print(f"\n-> {n} results saved to {out_dir.relative_to(ROOT)}/")
    con.close()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1:])
