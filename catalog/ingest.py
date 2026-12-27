"""One ordered feed, one writer, atomic batch checkpoints."""
import hashlib
import json
from xml.etree import ElementTree as ET

from .graph import validate
from .resolve import Resolver, key


def positive(x):
    if type(x) is not int or not 0 < x < 2**63:
        raise ValueError("invalid ID or sequence")
    return x


def label(s):
    if not isinstance(s, str) or not key(s) or len(s) > 256:
        raise ValueError("invalid label")
    return s.strip()


def seed(db, agents):
    if db.execute("SELECT count(*) FROM agents").fetchone()[0]:
        raise ValueError("registry already initialized")
    pubs = {positive(i) for kind, i, _, _ in agents if kind == 'publisher'}
    for kind, i, name, pub in agents:
        positive(i)
        label(name)
        if not ((kind == 'designer' and positive(pub) in pubs)
                or (kind == 'publisher' and pub is None)):
            raise ValueError("invalid authority")
    db.execute("BEGIN")
    try:
        db.executemany("INSERT INTO agents VALUES (?,?,?,?)", agents)
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise


def parse_xml(text):
    """Bounded UTF-8 string, single designer/publisher BGG thing subset."""
    if len(text) > 2_000_000 or '<!' in text:
        raise ValueError("unsafe or oversized XML")
    root = ET.fromstring(text)
    if root.tag != 'items' or not len(root):
        raise ValueError("empty or pending response")
    rows = []
    for item in root:
        if item.tag != 'item' or item.get('type') != 'boardgame':
            raise ValueError("unsupported item")
        title, = item.findall("name[@type='primary']")
        author, = item.findall("link[@type='boardgamedesigner']")
        pub, = item.findall("link[@type='boardgamepublisher']")
        rows.append(dict(id=int(item.attrib['id']), title=title.attrib['value'],
                         designer=author.attrib['value'], publisher=int(pub.attrib['id'])))
    return rows


def apply(db, batch):
    if set(batch) != {'schema', 'seq', 'source', 'rows'} or batch['schema'] != 'v1':
        raise ValueError("contract")
    seq = positive(batch['seq'])
    source = label(batch['source'])
    rows = batch['rows']
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty batch")
    digest = hashlib.sha256(json.dumps(batch, sort_keys=True, allow_nan=False).encode()).hexdigest()
    db.execute("BEGIN")
    try:
        prior = db.execute("SELECT digest FROM batches WHERE seq=?", [seq]).fetchone()
        if prior == (digest,):
            db.execute("ROLLBACK")
            return "replay"
        if seq != db.execute("SELECT coalesce(max(seq),0)+1 FROM batches").fetchone()[0]:
            raise ValueError("gap or conflicting replay")
        resolver = Resolver(db.execute(
            "SELECT id,label,publisher FROM agents WHERE kind='designer'").fetchall())
        publishers = {p for p, in db.execute(
            "SELECT id FROM agents WHERE kind='publisher'").fetchall()}
        seen = set()
        for row in rows:
            game = positive(row['id'])
            if game in seen:
                raise ValueError("duplicate event")
            seen.add(game)
            if set(row) == {'id', 'delete'} and row['delete'] is True:
                title = raw = pub = designer = score = None
                decision = 'delete'
            elif set(row) == {'id', 'title', 'designer', 'publisher'}:
                title, raw = label(row['title']), label(row['designer'])
                pub = positive(row['publisher'])
                if pub not in publishers:
                    raise ValueError("unknown publisher")
                designer, decision, score = resolver.match(raw, pub)
            else:
                raise ValueError("event shape")
            db.execute("INSERT INTO history VALUES (?,?,?,?,?,?,?,?)",
                       [seq, game, title, raw, pub, designer, decision, score])
            if decision == 'review':
                continue
            db.execute("DELETE FROM edges WHERE game=?", [game])
            db.execute("DELETE FROM games WHERE id=?", [game])
            if decision != 'delete':
                db.execute("INSERT INTO games VALUES (?,?)", [game, title])
                db.execute("INSERT INTO edges VALUES (?,'designer',?),(?,'publisher',?)",
                           [game, designer, game, pub])
        validate(db)
        db.execute("INSERT INTO batches VALUES (?,?,?)", [seq, digest, source])
        db.execute("COMMIT")
        return "committed"
    except Exception:
        db.execute("ROLLBACK")
        raise
