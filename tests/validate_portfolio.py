"""Verify local document links and prevent accidental tracking of private data."""
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote
from src.config import PROJECT_ROOT

EXCLUDED = re.compile(
    r"(^|/)(\.venv|venv|data|raw|PowerBI_Data|__pycache__)(/|$)"
    r"|(^|/)(\.env(?:\..*)?|credentials\.json|secrets\.json|"
    r"DataCoSupplyChainDataset\.csv|DescriptionDataCoSupplyChain\.csv|"
    r"tokenized_access_logs\.csv|fact_orders\.csv|fact_order_lines\.csv|dim_.*\.csv)$"
    r"|\.(sqlite3?|db|pbix|pbit|twb|twbx|hyper|tds|tdsx|pem|pfx|key|kdbx|pkl|joblib)$",
    re.IGNORECASE,
)

def main():
    count = 0
    for relative in ("README.md", "docs/analysis_results.md", "COPYRIGHT.md", "SECURITY.md"):
        path = PROJECT_ROOT / relative
        content = path.read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", content):
            if "://" in target or target.startswith("#"):
                continue
            resolved = (path.parent / unquote(target.split("#", 1)[0])).resolve()
            assert resolved.is_relative_to(PROJECT_ROOT), f"Link escapes repository: {target}"
            assert resolved.is_file(), f"Missing link in {relative}: {target}"
            count += 1
    tracked = subprocess.check_output(
        ["git", "-C", str(PROJECT_ROOT), "ls-files", "-z"], text=False
    ).decode("utf-8").split("\0")
    forbidden = [p for p in tracked if p and EXCLUDED.search(p)]
    assert not forbidden, f"Private inputs or credentials marked for publication: {forbidden}"
    print(f"PASS: {count} local documentation references; no excluded tracked filenames.")

if __name__ == "__main__":
    main()
