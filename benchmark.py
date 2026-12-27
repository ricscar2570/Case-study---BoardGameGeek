"""Synthetic graph benchmark. Linux, independent process per scale."""
import json
import resource
import sys
import time
from statistics import median
from catalog.graph import connect, validate


def run(n):
    if n < 1:
        raise ValueError("positive scale required")
    with connect() as db:
        start = time.perf_counter()
        db.execute("""
          INSERT INTO agents SELECT 'designer',i,'D'||i, i%1000 FROM range(100000) t(i);
          INSERT INTO agents SELECT 'publisher',i,'P'||i,NULL FROM range(1000) t(i);
        """)
        db.execute("INSERT INTO games SELECT i,'Game '||i FROM range(1,?) t(i)", [n+1])
        for kind, mod in [('designer', 100000), ('publisher', 1000)]:
            db.execute("INSERT INTO edges SELECT id,?,id%? FROM games", [kind, mod])
        loaded = time.perf_counter()
        validate(db)
        counts = db.execute("""SELECT count(*),count(*) FILTER(WHERE
            target <> CASE WHEN kind='designer' THEN game%100000 ELSE game%1000 END)
            FROM edges""").fetchone()
        if counts != (2*n, 0) or db.execute(
            "SELECT count(*) FROM games WHERE id<=? AND title='Game '||id", [n]
        ).fetchone()[0] != n:
            raise ValueError("graph reconciliation")
        verified = time.perf_counter()
        times = []
        expected = {(i%100000, i%1000): 1+(n-i)//100000 for i in range(1,min(n,100000)+1)}
        for _ in range(3):
            tick = time.perf_counter()
            rows = db.execute("SELECT * FROM collaborations").fetchall()
            times.append(time.perf_counter()-tick)
            if {(d,p): c for d,p,c in rows} != expected:
                raise ValueError("incorrect two-hop result")
        return dict(games=n, edges=2*n, mismatches=0, groups=len(rows),
                    load_s=round(loaded-start,4), validation_s=round(verified-loaded,4),
                    query_s=[round(x,4) for x in times], median_s=round(median(times),4),
                    max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == '__main__':
    print(json.dumps(run(int(sys.argv[1]))))
