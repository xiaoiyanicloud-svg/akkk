from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
SEEDS_DIR = ROOT_DIR / "scripts" / "seeds"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import AsyncSessionLocal, engine, init_db_tables  # noqa: E402
from app.data.generate_demo_assets import ensure_demo_assets  # noqa: E402
from app.services.seed_svc import upsert_merchant_seed  # noqa: E402


async def _run(seed_files: list[Path]) -> None:
    ensure_demo_assets()
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        for file_path in seed_files:
            payload = json.loads(file_path.read_text(encoding="utf-8"))
            summary = await upsert_merchant_seed(db, payload)
            users_str = ", ".join(f"{u['username']}({u['role']})" for u in summary["users"])
            models_str = ", ".join(f"{m['id']}[{m['code']}]" for m in summary["models"])
            print(
                f"[OK] {file_path.name} -> merchant={summary['merchant_id']} ({summary['merchant_name']}) "
                f"| users=[{users_str}] | models=[{models_str}]"
            )
    await engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Seed or update a factory tenant, owner/cs accounts, and product models from JSON."
    )
    parser.add_argument(
        "json_file",
        nargs="?",
        help="Path to a merchant seed JSON file (e.g. scripts/seeds/purespring.json)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Seed all *.json files in scripts/seeds/",
    )
    args = parser.parse_args()

    if args.all:
        files = sorted(SEEDS_DIR.glob("*.json"))
        if not files:
            print(f"No JSON seed files found in {SEEDS_DIR}", file=sys.stderr)
            return 1
    elif args.json_file:
        target = Path(args.json_file)
        if not target.is_absolute():
            target = (Path.cwd() / target).resolve()
        if not target.exists():
            print(f"Seed file not found: {target}", file=sys.stderr)
            return 1
        files = [target]
    else:
        parser.print_help()
        return 1

    asyncio.run(_run(files))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
