import pymysql


class DuplicateUsernameError(Exception):
    pass


class UserRepository:
    def __init__(self, conn):
        self.conn = conn

    def create(self, username, password_hash, role):
        try:
            with self.conn.cursor() as cur:
                cur.execute(
                    "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)",
                    (username, password_hash, role),
                )
                new_id = cur.lastrowid
        except pymysql.err.IntegrityError as exc:
            if exc.args and exc.args[0] == 1062:  # MariaDB's "duplicate entry" code
                raise DuplicateUsernameError() from exc
            raise
        return self.get_by_id(new_id)

    def get_by_id(self, user_id):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash, role FROM users WHERE id = %s", (user_id,)
            )
            return cur.fetchone()

    def get_by_username(self, username):
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT id, username, password_hash, role FROM users WHERE username = %s", (username,)
            )
            return cur.fetchone()
