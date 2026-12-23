COLUMNS = "id, title, director, release_year, rating, enrichment_status, created_at, updated_at"

SORTABLE = {"id": "id", "title": "title", "release_year": "release_year", "rating": "rating"}
UPDATABLE = {"title", "director", "release_year", "rating"}


class MovieRepository:
    def __init__(self, conn):
        self.conn = conn

    def create(self, title, director, release_year):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO movies (title, director, release_year) VALUES (%s, %s, %s)",
                (title, director, release_year),
            )
            new_id = cur.lastrowid
        return self.get(new_id)

    def get(self, movie_id):
        with self.conn.cursor() as cur:
            cur.execute(f"SELECT {COLUMNS} FROM movies WHERE id = %s", (movie_id,))
            return cur.fetchone()

    def list_movies(self, title=None, sort_by="id", order="asc", limit=50, offset=0):
        column = SORTABLE[sort_by]
        direction = "DESC" if order == "desc" else "ASC"

        sql = f"SELECT {COLUMNS} FROM movies"
        params = []
        if title:
            sql += " WHERE title LIKE %s"
            params.append(f"%{title}%")
        sql += f" ORDER BY ({column} IS NULL), {column} {direction}, id ASC LIMIT %s OFFSET %s"
        params += [limit, offset]

        with self.conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()

    def update(self, movie_id, fields):
        fields = {k: v for k, v in fields.items() if k in UPDATABLE}
        if fields:
            assignments = ", ".join(f"{column} = %s" for column in fields)
            with self.conn.cursor() as cur:
                cur.execute(
                    f"UPDATE movies SET {assignments} WHERE id = %s",
                    [*fields.values(), movie_id],
                )
        return self.get(movie_id)

    def delete(self, movie_id):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM movies WHERE id = %s", (movie_id,))
            return cur.rowcount > 0


    def complete_enrichment(self, movie_id, rating):
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE movies SET rating = IF(rating IS NULL, %s, rating), "
                "enrichment_status = %s WHERE id = %s",
                (rating, "COMPLETED", movie_id),
            )

    def set_enrichment_status(self, movie_id, status):
        with self.conn.cursor() as cur:
            cur.execute(
                "UPDATE movies SET enrichment_status = %s WHERE id = %s",
                (status, movie_id),
            )