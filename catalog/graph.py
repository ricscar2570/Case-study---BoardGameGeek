"""Typed property graph. Game and agent IDs have separate namespaces."""
import duckdb


def connect(path=":memory:"):
    db = duckdb.connect(str(path), config={"enable_external_access": False})
    db.execute("""
        SET threads=2;
        SET memory_limit='850MB';
        CREATE TABLE IF NOT EXISTS agents(
            kind VARCHAR, id BIGINT, label VARCHAR, publisher BIGINT,
            PRIMARY KEY(kind,id));
        CREATE TABLE IF NOT EXISTS games(id BIGINT, title VARCHAR);
        CREATE TABLE IF NOT EXISTS edges(game BIGINT, kind VARCHAR, target BIGINT);
        CREATE TABLE IF NOT EXISTS batches(
            seq BIGINT PRIMARY KEY, digest VARCHAR UNIQUE, source VARCHAR);
        CREATE TABLE IF NOT EXISTS history(
            seq BIGINT, game BIGINT, title VARCHAR, raw_name VARCHAR,
            publisher BIGINT, designer BIGINT, decision VARCHAR, score DOUBLE);
        CREATE OR REPLACE VIEW review AS
            SELECT h.* FROM history h
            JOIN (SELECT game,max(seq) seq FROM history GROUP BY game)
            USING(game,seq) WHERE decision='review';
        CREATE OR REPLACE VIEW collaborations AS
            SELECT d.target designer,p.target publisher,count(*) games
            FROM edges d JOIN edges p ON d.game=p.game
            WHERE d.kind='designer' AND p.kind='publisher' GROUP BY 1,2;
    """)
    return db


def validate(db):
    """Check all rows, including missing and duplicate edges."""
    checks = {
        "invalid game": "SELECT 1 FROM games WHERE id IS NULL OR id<=0 OR coalesce(trim(title),'')=''",
        "duplicate game": "SELECT id FROM games GROUP BY id HAVING count(*)>1",
        "orphan agent": """SELECT 1 FROM edges e ANTI JOIN agents a
                            ON e.kind=a.kind AND e.target=a.id""",
        "orphan game": "SELECT 1 FROM edges e ANTI JOIN games g ON e.game=g.id",
        "shape": """SELECT g.id FROM games g LEFT JOIN edges e ON g.id=e.game
                    GROUP BY g.id HAVING count(*)<>2 OR
                    count(*) FILTER (WHERE kind='designer')<>1 OR
                    count(*) FILTER (WHERE kind='publisher')<>1""",
    }
    for reason, sql in checks.items():
        if db.execute(sql + " LIMIT 1").fetchone():
            raise ValueError(reason)
