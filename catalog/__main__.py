"""Local command line interface. Use one process per database."""
import argparse
import json
from pathlib import Path
from .graph import connect, validate
from .paths import peers
from .ingest import apply, parse_xml, seed

parser = argparse.ArgumentParser()
parser.add_argument("database")
commands = parser.add_subparsers(dest="action", required=True)
for command in ("seed", "apply", "xml"):
    sub = commands.add_parser(command)
    sub.add_argument("file", type=Path)
    if command == "xml":
        sub.add_argument("seq", type=int)
commands.add_parser("status")
commands.add_parser("peers").add_argument("designer", type=int)
args = parser.parse_args()
with connect(args.database) as db:
    if args.action == "seed":
        seed(db, json.loads(args.file.read_text(encoding="utf8")))
    elif args.action == "apply":
        print(apply(db, json.loads(args.file.read_text(encoding="utf8"))))
    elif args.action == "xml":
        print(apply(db, dict(schema="v1", seq=args.seq, source=args.file.name,
                             rows=parse_xml(args.file.read_text(encoding="utf8")))))
    validate(db)
    if args.action == "peers":
        print("shared publisher paths", peers(db, args.designer))
    for table in ("batches", "games", "edges", "review"):
        print(table, db.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
    print("top collaborations", db.execute(
        "SELECT * FROM collaborations ORDER BY games DESC,designer,publisher LIMIT 10").fetchall())
