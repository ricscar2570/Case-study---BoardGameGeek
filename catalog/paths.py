"""Find designers connected through a shared publisher, with witness games."""
def peers(db, designer):
    return db.execute("""
        WITH credits AS (
            SELECT d.game, d.target author_id, p.target pub
            FROM edges d JOIN edges p ON p.game=d.game
            WHERE d.kind='designer' AND p.kind='publisher'
        ), witnesses AS (
            SELECT author_id,pub,min(game) game FROM credits GROUP BY 1,2
        )
        SELECT a.game, p.label, b.game, artist.id, artist.label
        FROM witnesses a JOIN witnesses b ON a.pub=b.pub
        JOIN agents p ON p.kind='publisher' AND p.id=a.pub
        JOIN agents artist ON artist.kind='designer' AND artist.id=b.author_id
        WHERE a.author_id=? AND b.author_id<>a.author_id
        ORDER BY p.id,artist.id
    """,[designer]).fetchall()
