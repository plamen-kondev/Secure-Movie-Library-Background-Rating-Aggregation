from datetime import datetime

from app.repositories.users import DuplicateUsernameError


def now():
    return datetime.now().replace(microsecond=0)


class FakeMovieRepository:
    def __init__(self):
        self.rows = {}
        self.next_id = 1

    def create(self, title, director, release_year):
        row = {
            "id": self.next_id,
            "title": title,
            "director": director,
            "release_year": release_year,
            "rating": None,
            "enrichment_status": "PENDING",
            "created_at": now(),
            "updated_at": now(),
        }
        self.rows[self.next_id] = row
        self.next_id += 1
        return dict(row)

    def get(self, movie_id):
        row = self.rows.get(movie_id)
        return dict(row) if row else None

    def list_movies(self, title=None, sort_by="id", order="asc", limit=50, offset=0):
        rows = [dict(r) for r in self.rows.values()]
        if title:
            rows = [r for r in rows if title.lower() in r["title"].lower()]
        with_value = [r for r in rows if r[sort_by] is not None]
        without_value = [r for r in rows if r[sort_by] is None]
        with_value.sort(key=lambda r: (r[sort_by], r["id"]), reverse=(order == "desc"))
        return (with_value + without_value)[offset : offset + limit]

    def update(self, movie_id, fields):
        row = self.rows.get(movie_id)
        if row is None:
            return None
        row.update(fields)
        row["updated_at"] = now()
        return dict(row)

    def delete(self, movie_id):
        return self.rows.pop(movie_id, None) is not None


class FakeUserRepository:
    def __init__(self):
        self.rows = {}
        self.next_id = 1

    def create(self, username, password_hash, role):
        if self.get_by_username(username):
            raise DuplicateUsernameError()
        row = {"id": self.next_id, "username": username, "password_hash": password_hash, "role": role}
        self.rows[self.next_id] = row
        self.next_id += 1
        return dict(row)

    def get_by_id(self, user_id):
        row = self.rows.get(user_id)
        return dict(row) if row else None

    def get_by_username(self, username):
        for row in self.rows.values():
            if row["username"].lower() == username.lower():
                return dict(row)
        return None
