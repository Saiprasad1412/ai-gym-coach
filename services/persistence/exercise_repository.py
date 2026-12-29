"""Account-scoped workout storage. No raw camera data is stored."""
import os, re, hashlib, hmac, secrets, sqlite3, contextlib
from pathlib import Path
from datetime import datetime,timezone

_DB_PATH = Path(__file__).resolve().parents[2] / ".local" / "data.db"
ITERATIONS = 600_000

class Db:
    def __init__(self,conn,pg): self.conn,self.pg=conn,pg
    def execute(self,sql,params=()):
        return self.conn.execute(sql.replace("?", "%s") if self.pg else sql,params)

@contextlib.contextmanager
def connection():
    url=os.getenv("GYM_DATABASE_URL")
    if url:
        import psycopg, certifi
        from psycopg.rows import dict_row
        with psycopg.connect(url,row_factory=dict_row,connect_timeout=8,sslmode="verify-full",sslrootcert=certifi.where()) as conn:
            yield Db(conn,True)
    else:
        if os.getenv("RENDER"): raise RuntimeError("Hosted database configuration required")
        _DB_PATH.parent.mkdir(parents=True,exist_ok=True)
        conn=sqlite3.connect(_DB_PATH,timeout=10)
        conn.row_factory=sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn: yield Db(conn,False)
        finally: conn.close()

def init_db():
    with connection() as db:
        db.execute("CREATE TABLE IF NOT EXISTS gym_users (id TEXT PRIMARY KEY,username TEXT NOT NULL UNIQUE,password_hash TEXT NOT NULL,created_at TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS gym_workouts (id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES gym_users(id),exercise_name TEXT NOT NULL,reps INTEGER NOT NULL CHECK(reps>=0),sets INTEGER NOT NULL CHECK(sets>=0),time INTEGER NOT NULL CHECK(time>=0),created_at TEXT NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS gym_workouts_user_idx ON gym_workouts(user_id,created_at)")

def normalize(username): return username.strip().lower()
def _now():return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _digest(password,salt):
    return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),ITERATIONS).hex()
def _hash(password):
    salt=secrets.token_hex(16)
    return salt+":"+_digest(password,salt)
def register(username,password):
    username=normalize(username)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,39}",username):
        raise ValueError("Use 3–40 letters, numbers, dots, dashes or underscores.")
    if not 8<=len(password)<=128:raise ValueError("Choose a password with 8–128 characters.")
    ident=secrets.token_hex(16)
    with connection() as db:
        cur=db.execute("INSERT INTO gym_users(id,username,password_hash,created_at) VALUES(?,?,?,?) ON CONFLICT(username) DO NOTHING",(ident,username,_hash(password),_now()))
        if cur.rowcount!=1:raise ValueError("That username is already taken.")
    return {"id":ident,"username":username}
def authenticate(username,password):
    if len(password)>128 or len(username)>100:return None
    with connection() as db:
        row=db.execute("SELECT id,username,password_hash FROM gym_users WHERE username=?",(normalize(username),)).fetchone()
    salt,expected=(row["password_hash"].split(":",1) if row else ("0"*32,"0"*64))
    actual=_digest(password,salt)
    if row and hmac.compare_digest(actual,expected):return {"id":row["id"],"username":row["username"]}
    return None

def save_workout(user_id,session_id,exercise_name,reps,sets,seconds):
    if not user_id or not session_id or min(reps,sets,seconds)<0:raise ValueError("Invalid workout")
    with connection() as db:
        db.execute("INSERT INTO gym_workouts(id,user_id,exercise_name,reps,sets,time,created_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",(session_id,user_id,exercise_name,int(reps),int(sets),int(seconds),_now()))

def get_users_exercises(user_id):
    if not user_id:return []
    with connection() as db:
        return [dict(row) for row in db.execute("SELECT exercise_name,reps,sets,time,created_at FROM gym_workouts WHERE user_id=? ORDER BY created_at DESC",(user_id,)).fetchall()]


