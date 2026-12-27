import json
import subprocess
import sys
from pathlib import Path

import pytest
from benchmark import run
from catalog.graph import connect, validate
from catalog.ingest import apply, parse_xml, seed
from catalog.resolve import Resolver

agents = json.loads(Path("examples/agents.json").read_text())
xml = Path("examples/games.xml").read_text()
game = parse_xml(xml)[0]


def batch(seq=1, *rows):
    return dict(seq=seq, schema="v1", source="fixture", rows=list(rows) or [game])


@pytest.fixture
def db():
    with connect() as handle:
        seed(handle, agents)
        yield handle


@pytest.mark.parametrize("name,decision", [
    ("Ada Monteluna", "exact"), ("MONTELUNA, Àda", "exact"),
    ("Ada Montelna", "fuzzy"), ("A. Monteluna", "review"),
    ("Monteluna", "review"), ("Someone Else", "review")])
def test_match(name, decision):
    r = Resolver([(10, "Ada Monteluna", 1)])
    assert r.match(name, 1)[1] == decision
    assert r.match(name, 2)[0] is None


@pytest.mark.parametrize("other", ["Ada Monteluna", "Ada Montelunna"])
def test_homonyms(other):
    assert Resolver([(1, "Ada Monteluna", 1), (2, other, 1)]).match(
        "Ada Monteluna", 1)[0] is None


@pytest.mark.parametrize("text", ["<items/>", "<pending/>", "<items><item/></items>",
    "<!DOCTYPE items><items/>", "a"*2000001, xml.replace("primary","alternate"),
    xml.replace("</item>", '<link type="boardgamedesigner" value="X"/></item>')])
def test_xml_contract(text):
    with pytest.raises(ValueError):
        parse_xml(text)


def test_lifecycle(db):
    assert apply(db, batch()) == 'committed'
    assert apply(db, batch()) == 'replay'
    apply(db, json.loads(Path("examples/update.json").read_text()))
    assert db.execute("SELECT title FROM games WHERE id=101").fetchone() == ("Moon Orchard",)
    assert db.execute("SELECT game FROM review").fetchall() == [(101,)]
    apply(db, batch(3, dict(game, title="Corrected", designer="Mira Stellare")))
    assert db.execute("SELECT * FROM collaborations").fetchall() == [(3,1,2)]
    assert not db.execute("SELECT * FROM review").fetchall()
    apply(db, batch(4, dict(id=101, delete=True)))
    assert apply(db, batch()) == 'replay'
    assert db.execute("SELECT id FROM games").fetchall() == [(102,)]
    assert db.execute("SELECT decision FROM history WHERE game=101 ORDER BY seq").fetchall() == [
        ('exact',), ('review',), ('exact',), ('delete',)]


@pytest.mark.parametrize("invalid", [
    dict(batch(),schema="v2"), dict(batch(),rows=[]), batch(2), batch(True),
    batch(1,game,game), batch(1,dict(game,id=-1)), batch(1,dict(game,publisher=100)),
    batch(1,dict(game,title=' ')), batch(1,dict(game,extra=1)),
    batch(1,dict(id=11, delete=False)), batch(1,dict(game,designer=None))])
def test_contract(db, invalid):
    with pytest.raises(ValueError):
        apply(db,invalid)
    for table in ('games','edges','history','batches'):
        assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


def test_conflict(db):
    apply(db,batch())
    with pytest.raises(ValueError):
        apply(db,batch(1,dict(game,title='Changed')))
    with pytest.raises(ValueError):
        seed(db,agents)


def test_seed():
    with connect() as db:
        with pytest.raises(ValueError):
            seed(db,[["designer",9,"Unknown",1]])
        with pytest.raises(Exception,match="duplicate key"):
            seed(db,agents+agents)
        seed(db,agents)


@pytest.mark.parametrize("change", ["INSERT INTO games SELECT * FROM games",
    "UPDATE games SET title=''", "UPDATE edges SET target=88",
    "UPDATE edges SET game=999", "DELETE FROM edges"])
def test_corrupt_graph(db, change):
    apply(db,batch())
    db.execute(change)
    with pytest.raises(ValueError):
        validate(db)


def test_crash_recovery(tmp_path):
    path = tmp_path / 'fixture.db'
    with connect(path) as db:
        seed(db,agents)
        apply(db,batch())
    code = """
import os,sys,json
from catalog import ingest
from catalog.graph import connect
db=connect(sys.argv[1])
ingest.validate=lambda db: os._exit(43)
ingest.apply(db,json.load(open('examples/update.json')))
"""
    assert subprocess.run([sys.executable,'-c',code,str(path)]).returncode == 43
    with connect(path) as db:
        assert db.execute('SELECT count(*) FROM history').fetchone() == (1,)
        assert db.execute('SELECT * FROM collaborations').fetchall() == [(2,1,1)]
        assert apply(db,json.loads(Path('examples/update.json').read_text())) == 'committed'


def test_cli(tmp_path):
    for args in [['seed','examples/agents.json'],['xml','examples/games.xml','1'],
                 ['apply','examples/update.json'], ['status']]:
        out = subprocess.check_output([sys.executable,'-m','catalog',str(tmp_path/'demo.db'),*args])
    assert b'edges 4' in out and b'review 1' in out


def test_benchmark():
    assert run(100003)['edges'] == 200006


def test_paths(db):
    from catalog.paths import peers
    apply(db,batch())
    apply(db,json.loads(Path('examples/update.json').read_text()))
    assert peers(db,2) == [(101,'Paper Moon',102,3,'Mira Stellare')]
    assert peers(db,9) == []
    apply(db,batch(3,dict(id=102,delete=True)))
    assert not peers(db,2)
