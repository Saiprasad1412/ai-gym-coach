"""Account-scoped workout storage. No raw camera data is stored."""
import os,re,hashlib,hmac,secrets,sqlite3,contextlib,json,time
from pathlib import Path
from datetime import datetime,timezone
from services.tracking.fitness import MET,valid_timezone,kcal_estimate,workout_day
_DB_PATH=Path(__file__).resolve().parents[2]/".local"/"data.db"
ITERATIONS=600_000
class Db:
    def __init__(self,conn,pg):self.conn,self.pg=conn,pg
    def execute(self,sql,params=()):return self.conn.execute(sql.replace("?","%s") if self.pg else sql,params)
@contextlib.contextmanager
def connection():
    url=os.getenv("GYM_DATABASE_URL")
    if url:
        import psycopg,certifi
        from psycopg.rows import dict_row
        with psycopg.connect(url,row_factory=dict_row,connect_timeout=8,sslmode="verify-full",sslrootcert=certifi.where()) as conn:yield Db(conn,True)
    else:
        if os.getenv("RENDER"):raise RuntimeError("Hosted database configuration required")
        _DB_PATH.parent.mkdir(parents=True,exist_ok=True);conn=sqlite3.connect(_DB_PATH,timeout=10);conn.row_factory=sqlite3.Row;conn.execute("PRAGMA foreign_keys=ON")
        try:
            with conn:yield Db(conn,False)
        finally:conn.close()
def init_db():
    with connection() as db:
        db.execute("CREATE TABLE IF NOT EXISTS gym_users (id TEXT PRIMARY KEY,username TEXT NOT NULL UNIQUE,password_hash TEXT NOT NULL,created_at TEXT NOT NULL,credential_version INTEGER NOT NULL DEFAULT 0)")
        db.execute("CREATE TABLE IF NOT EXISTS gym_workouts (id TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES gym_users(id),exercise_name TEXT NOT NULL,reps INTEGER NOT NULL CHECK(reps>=0),sets INTEGER NOT NULL CHECK(sets>=0),time INTEGER NOT NULL CHECK(time>=0),created_at TEXT NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS gym_workouts_user_idx ON gym_workouts(user_id,created_at)")
        db.execute("CREATE TABLE IF NOT EXISTS gym_identities (provider TEXT NOT NULL,subject TEXT NOT NULL,user_id TEXT NOT NULL REFERENCES gym_users(id) ON DELETE CASCADE,email TEXT,PRIMARY KEY(provider,subject))")
        db.execute("CREATE TABLE IF NOT EXISTS gym_profiles (user_id TEXT PRIMARY KEY REFERENCES gym_users(id) ON DELETE CASCADE,display_name TEXT NOT NULL DEFAULT '',height_cm REAL,weight_kg REAL,tz TEXT NOT NULL DEFAULT 'Asia/Kolkata',coach_voice INTEGER NOT NULL DEFAULT 1)")
        db.execute("CREATE TABLE IF NOT EXISTS gym_workout_details (workout_id TEXT PRIMARY KEY REFERENCES gym_workouts(id) ON DELETE CASCADE,active_seconds INTEGER NOT NULL DEFAULT 0,hold_seconds INTEGER NOT NULL DEFAULT 0,kcal REAL,local_day TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS gym_daily_plan (user_id TEXT NOT NULL REFERENCES gym_users(id) ON DELETE CASCADE,day TEXT NOT NULL,exercise_name TEXT NOT NULL,sets INTEGER NOT NULL,target INTEGER NOT NULL,position INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(user_id,day,exercise_name))")
        db.execute("CREATE TABLE IF NOT EXISTS gym_plan_days (user_id TEXT NOT NULL REFERENCES gym_users(id) ON DELETE CASCADE,day TEXT NOT NULL,PRIMARY KEY(user_id,day))")
        db.execute("CREATE TABLE IF NOT EXISTS gym_routine_resume (user_id TEXT NOT NULL REFERENCES gym_users(id) ON DELETE CASCADE,day TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(user_id,day))")
        if db.pg:db.execute("ALTER TABLE gym_users ADD COLUMN IF NOT EXISTS credential_version INTEGER NOT NULL DEFAULT 0")
        elif "credential_version" not in {r["name"] for r in db.execute("PRAGMA table_info(gym_users)").fetchall()}:db.execute("ALTER TABLE gym_users ADD COLUMN credential_version INTEGER NOT NULL DEFAULT 0")
        if db.pg:db.execute("ALTER TABLE gym_profiles ADD COLUMN IF NOT EXISTS coach_voice INTEGER NOT NULL DEFAULT 1")
        elif "coach_voice" not in {r["name"] for r in db.execute("PRAGMA table_info(gym_profiles)").fetchall()}:db.execute("ALTER TABLE gym_profiles ADD COLUMN coach_voice INTEGER NOT NULL DEFAULT 1")
        if db.pg:db.execute("ALTER TABLE gym_daily_plan ADD COLUMN IF NOT EXISTS position INTEGER NOT NULL DEFAULT 0")
        elif "position" not in {r["name"] for r in db.execute("PRAGMA table_info(gym_daily_plan)").fetchall()}:db.execute("ALTER TABLE gym_daily_plan ADD COLUMN position INTEGER NOT NULL DEFAULT 0")
def normalize(x):return x.strip().lower()
def _now():return datetime.now(timezone.utc).isoformat(timespec="seconds")
def _digest(password,salt):return hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),ITERATIONS).hex()
def _hash(password):
    salt=secrets.token_hex(16);return salt+":"+_digest(password,salt)
def _password(password):
    if not 8<=len(password)<=128:raise ValueError("Choose a password with 8-128 characters.")
def register(username,password):
    username=normalize(username)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_.-]{2,39}",username):raise ValueError("Use a valid username.")
    _password(password);ident=secrets.token_hex(16)
    with connection() as db:
        cur=db.execute("INSERT INTO gym_users(id,username,password_hash,created_at) VALUES(?,?,?,?) ON CONFLICT(username) DO NOTHING",(ident,username,_hash(password),_now()))
        if cur.rowcount!=1:raise ValueError("That username is already taken.")
    return {"id":ident,"username":username,"credential_version":0}
def validate_email(email):
    email=normalize(email)
    if len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+",email):raise ValueError("Enter a valid email address.")
    return email
def register_email(email,password):
    email=validate_email(email);_password(password);ident=secrets.token_hex(16);username="user-"+ident[:12]
    with connection() as db:
        db.execute("INSERT INTO gym_users(id,username,password_hash,created_at) VALUES(?,?,?,?)",(ident,username,_hash(password),_now()))
        cur=db.execute("INSERT INTO gym_identities(provider,subject,user_id,email) VALUES('email',?,?,?) ON CONFLICT(provider,subject) DO NOTHING",(email,ident,email))
        if cur.rowcount!=1:raise ValueError("An account already exists for this email. Sign in instead.")
    return {"id":ident,"username":username,"credential_version":0}
def authenticate(identifier,password):
    if len(password)>128 or len(identifier)>254:return None
    with connection() as db:
        if "@" in identifier:
            row=db.execute("SELECT u.id,u.username,u.password_hash,u.credential_version FROM gym_users u JOIN gym_identities i ON i.user_id=u.id WHERE i.provider='email' AND i.subject=?",(normalize(identifier),)).fetchone()
        else:row=db.execute("SELECT id,username,password_hash,credential_version FROM gym_users WHERE username=? AND NOT EXISTS(SELECT 1 FROM gym_identities WHERE user_id=gym_users.id AND provider='google')",(normalize(identifier),)).fetchone()
    salt,expected=(row["password_hash"].split(":",1) if row else ("0"*32,"0"*64))
    actual=_digest(password,salt)
    if row and hmac.compare_digest(actual,expected):return {"id":row["id"],"username":row["username"],"credential_version":row["credential_version"]}
    return None
def credential_version(user_id):
    with connection() as db:row=db.execute("SELECT credential_version FROM gym_users WHERE id=?",(user_id,)).fetchone()
    return row["credential_version"] if row else None
def change_password(user_id,current,new):
    _password(new)
    if len(current)>128 or current==new:raise ValueError("Choose a new password different from your current password.")
    with connection() as db:
        row=db.execute("SELECT password_hash,credential_version FROM gym_users WHERE id=? AND NOT EXISTS(SELECT 1 FROM gym_identities WHERE user_id=gym_users.id AND provider='google')",(user_id,)).fetchone()
        if not row:raise ValueError("Manage your Google account password with Google.")
        salt,digest=row["password_hash"].split(":",1)
        if not hmac.compare_digest(_digest(current,salt),digest):raise ValueError("Current password is incorrect.")
        cur=db.execute("UPDATE gym_users SET password_hash=?,credential_version=credential_version+1 WHERE id=? AND credential_version=?",(_hash(new),user_id,row["credential_version"]))
        if cur.rowcount!=1:raise ValueError("The password changed. Sign in and retry.")
        return row["credential_version"]+1
def google_user(subject,email,verified):
    if verified is not True or not isinstance(subject,str) or not subject or len(subject)>255:raise ValueError("Google must verify your email before sign-in.")
    email=validate_email(email)
    with connection() as db:
        row=db.execute("SELECT u.id,u.username FROM gym_users u JOIN gym_identities i ON i.user_id=u.id WHERE i.provider='google' AND i.subject=?",(subject,)).fetchone()
        if row:return dict(row)
        ident=secrets.token_hex(16);username="google-"+ident[:12]
        db.execute("INSERT INTO gym_users(id,username,password_hash,created_at) VALUES(?,?,?,?)",(ident,username,_hash(secrets.token_urlsafe(32)),_now()))
        cur=db.execute("INSERT INTO gym_identities(provider,subject,user_id,email) VALUES('google',?,?,?) ON CONFLICT(provider,subject) DO NOTHING",(subject,ident,email))
        if cur.rowcount!=1:
            db.execute("DELETE FROM gym_users WHERE id=?",(ident,))
            row=db.execute("SELECT u.id,u.username FROM gym_users u JOIN gym_identities i ON i.user_id=u.id WHERE i.provider='google' AND i.subject=?",(subject,)).fetchone();return dict(row)
    return {"id":ident,"username":username}
def get_profile(user_id):
    with connection() as db:
        row=db.execute("SELECT display_name,height_cm,weight_kg,tz,coach_voice FROM gym_profiles WHERE user_id=?",(user_id,)).fetchone()
        account=db.execute("SELECT username,created_at FROM gym_users WHERE id=?",(user_id,)).fetchone()
        idn=db.execute("SELECT provider,email FROM gym_identities WHERE user_id=? ORDER BY provider",(user_id,)).fetchone()
    return {**({"display_name":"","height_cm":None,"weight_kg":None,"tz":"Asia/Kolkata","coach_voice":1} if not row else dict(row)),**(dict(account) if account else {}),"email":idn["email"] if idn else None,"provider":idn["provider"] if idn else "legacy"}
def save_profile(user_id,display_name,height,weight,tz):
    if height is not None and not 80<=height<=250:raise ValueError("Enter height in cm between 80 and 250.")
    if weight is not None and not 20<=weight<=350:raise ValueError("Enter weight in kg between 20 and 350.")
    if not valid_timezone(tz):raise ValueError("Invalid timezone.")
    with connection() as db:db.execute("INSERT INTO gym_profiles(user_id,display_name,height_cm,weight_kg,tz) VALUES(?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET display_name=excluded.display_name,height_cm=excluded.height_cm,weight_kg=excluded.weight_kg,tz=excluded.tz",(user_id,display_name.strip()[:60],height,weight,tz))
def save_browser_timezone(user_id,tz):
    if not valid_timezone(tz):return False
    with connection() as db:
        db.execute("INSERT INTO gym_profiles(user_id,tz) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET tz=excluded.tz WHERE gym_profiles.tz<>excluded.tz",(user_id,tz))
    return True
def save_coach_voice(user_id,enabled):
    with connection() as db:
        db.execute("INSERT INTO gym_profiles(user_id,coach_voice) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET coach_voice=excluded.coach_voice",(user_id,int(bool(enabled))))
def save_workout(user_id,session_id,exercise_name,reps,sets,seconds,active_seconds=0,hold_seconds=0,resume=False):
    if not user_id or not session_id or min(reps,sets,seconds,active_seconds,hold_seconds)<0:raise ValueError("Invalid workout")
    profile=get_profile(user_id);active_seconds=min(int(seconds),int(active_seconds));now=_now()
    kcal=kcal_estimate(exercise_name,profile["weight_kg"],active_seconds)
    with connection() as db:
        cur=db.execute("INSERT INTO gym_workouts(id,user_id,exercise_name,reps,sets,time,created_at) VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO NOTHING",(session_id,user_id,exercise_name,int(reps),int(sets),int(seconds),now))
        if cur.rowcount==1:db.execute("INSERT INTO gym_workout_details(workout_id,active_seconds,hold_seconds,kcal,local_day) VALUES(?,?,?,?,?)",(session_id,active_seconds,int(hold_seconds),kcal,workout_day(now,profile["tz"])))
        elif resume:
            # Update only the authenticated user's original attempt; never append
            # already-counted reps or change its original date.
            cur=db.execute("UPDATE gym_workouts SET reps=?,sets=?,time=? WHERE id=? AND user_id=? AND exercise_name=? AND reps<=? AND sets<=? AND time<=?",(int(reps),int(sets),int(seconds),session_id,user_id,exercise_name,int(reps),int(sets),int(seconds)))
            if cur.rowcount==1:db.execute("UPDATE gym_workout_details SET active_seconds=?,hold_seconds=?,kcal=? WHERE workout_id=? AND hold_seconds<=? AND active_seconds<=?",(active_seconds,int(hold_seconds),kcal,session_id,int(hold_seconds),active_seconds))
def get_routine_resume(user_id,day):
    with connection() as db:row=db.execute("SELECT payload FROM gym_routine_resume WHERE user_id=? AND day=?",(user_id,day)).fetchone()
    return json.loads(row["payload"]) if row else None
def save_routine_resume(user_id,day,payload):
    with connection() as db:db.execute("INSERT INTO gym_routine_resume(user_id,day,payload) VALUES(?,?,?) ON CONFLICT(user_id,day) DO UPDATE SET payload=excluded.payload",(user_id,day,json.dumps(payload)))
def clear_routine_resume(user_id,day):
    with connection() as db:db.execute("DELETE FROM gym_routine_resume WHERE user_id=? AND day=?",(user_id,day))

def get_users_exercises(user_id):
    if not user_id:return []
    profile=get_profile(user_id)
    with connection() as db:rows=[dict(row) for row in db.execute("SELECT w.exercise_name,w.reps,w.sets,w.time,w.created_at,d.active_seconds,d.hold_seconds,d.kcal,d.local_day FROM gym_workouts w LEFT JOIN gym_workout_details d ON d.workout_id=w.id WHERE w.user_id=? ORDER BY w.created_at DESC",(user_id,)).fetchall()]
    for row in rows:
        row["local_day"]=row["local_day"] or workout_day(row["created_at"],profile["tz"])
        row["hold_seconds"]=row["hold_seconds"] or 0;row["active_seconds"]=row["active_seconds"] or 0
    return rows
def _effective_plan(db,user_id,day):
    # Most recent explicitly saved routine at or before this local date.
    # Legacy nonempty plans still work; a plan-day marker remembers an
    # intentionally empty routine so older exercises cannot reappear.
    row=db.execute("SELECT day FROM gym_daily_plan WHERE user_id=? AND day<=? UNION SELECT day FROM gym_plan_days WHERE user_id=? AND day<=? ORDER BY day DESC LIMIT 1",(user_id,day,user_id,day)).fetchone()
    if not row:return []
    return [dict(r) for r in db.execute("SELECT exercise_name,sets,target FROM gym_daily_plan WHERE user_id=? AND day=? ORDER BY position,exercise_name",(user_id,row["day"])).fetchall()]
def set_day_plan(user_id,day,entries):
    entries=list(entries)
    for exercise,sets,target in entries:
        if exercise not in MET or not 1<=sets<=20 or not (1<=target<=180 if exercise=="Plank" else 1<=target<=50):raise ValueError("Invalid plan target.")
    with connection() as db:
        previous=[(r["exercise_name"],r["sets"],r["target"]) for r in _effective_plan(db,user_id,day)]
        if previous!=[tuple(e) for e in entries]:db.execute("DELETE FROM gym_routine_resume WHERE user_id=? AND day=?",(user_id,day))
        db.execute("INSERT INTO gym_plan_days(user_id,day) VALUES(?,?) ON CONFLICT(user_id,day) DO NOTHING",(user_id,day))
        db.execute("DELETE FROM gym_daily_plan WHERE user_id=? AND day=?",(user_id,day))
        for position,(exercise,sets,target) in enumerate(entries):db.execute("INSERT INTO gym_daily_plan(user_id,day,exercise_name,sets,target,position) VALUES(?,?,?,?,?,?)",(user_id,day,exercise,sets,target,position))
def get_day_plan(user_id,day):
    with connection() as db:return _effective_plan(db,user_id,day)
