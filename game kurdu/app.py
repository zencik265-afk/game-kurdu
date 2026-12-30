import os, sqlite3, secrets, time
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_socketio import SocketIO, emit, join_room
from werkzeug.security import generate_password_hash, check_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "game_kurdu.db")
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-before-deploying")
socketio = SocketIO(app, cors_allowed_origins=[])

def db():
    con=sqlite3.connect(DB)
    con.row_factory=sqlite3.Row
    return con

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            bio TEXT DEFAULT '', xp INTEGER DEFAULT 0, is_admin INTEGER DEFAULT 0)""")
        con.execute("""CREATE TABLE IF NOT EXISTS messages(
            id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL,
            body TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        con.execute("""CREATE TABLE IF NOT EXISTS reports(
            id INTEGER PRIMARY KEY AUTOINCREMENT, reporter TEXT, target TEXT,
            reason TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        # First registered account becomes admin. Set ADMIN_USERNAME to choose explicitly.
        admin=os.environ.get("ADMIN_USERNAME")
        if admin:
            con.execute("UPDATE users SET is_admin=1 WHERE username=?", (admin,))

init_db()

def current_user():
    if "uid" not in session: return None
    with db() as con: return con.execute("SELECT id,username,bio,xp,is_admin FROM users WHERE id=?", (session["uid"],)).fetchone()

def login_required(fn):
    @wraps(fn)
    def wrapper(*a,**kw):
        if not current_user():
            flash("Devam etmek için giriş yapmalısın.", "error")
            return redirect(url_for("login"))
        return fn(*a,**kw)
    return wrapper

@app.context_processor
def inject_user():
    return {"user": current_user()}

@app.route("/")
def index():
    with db() as con:
        count=con.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]
    return render_template("index.html", member_count=count)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username=request.form.get("username","").strip()
        password=request.form.get("password","")
        if not 3<=len(username)<=20 or not username.replace("_","").isalnum():
            flash("Kullanıcı adı 3-20 karakter olmalı; harf, rakam ve _ kullan.", "error")
        elif len(password)<8:
            flash("Şifre en az 8 karakter olmalı.", "error")
        else:
            try:
                with db() as con:
                    first=con.execute("SELECT COUNT(*) n FROM users").fetchone()["n"]==0
                    cur=con.execute("INSERT INTO users(username,password,is_admin) VALUES(?,?,?)",
                        (username,generate_password_hash(password),1 if first else 0))
                    session["uid"]=cur.lastrowid
                flash("Hesabın hazır. GAME KURDU'ya hoş geldin!", "success")
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("Bu kullanıcı adı alınmış.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        with db() as con:
            u=con.execute("SELECT * FROM users WHERE username=?", (request.form.get("username","").strip(),)).fetchone()
        if u and check_password_hash(u["password"],request.form.get("password","")):
            session.clear(); session["uid"]=u["id"]
            return redirect(url_for("dashboard"))
        flash("Kullanıcı adı veya şifre hatalı.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear(); return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    with db() as con:
        top=con.execute("SELECT username,xp FROM users ORDER BY xp DESC, username LIMIT 8").fetchall()
    return render_template("dashboard.html", top=top)

@app.route("/games")
def games(): return render_template("games.html")

@app.route("/game/<slug>")
@login_required
def game(slug):
    if slug not in ("reaction","guess","tictactoe"): return redirect(url_for("games"))
    return render_template("game.html", slug=slug)

@app.route("/chat")
@login_required
def chat():
    with db() as con:
        messages=con.execute("SELECT username,body,created_at FROM messages ORDER BY id DESC LIMIT 60").fetchall()
    return render_template("chat.html", messages=list(reversed(messages)))

@app.route("/profile", methods=["GET","POST"])
@login_required
def profile():
    u=current_user()
    if request.method=="POST":
        bio=request.form.get("bio","").strip()[:160]
        with db() as con: con.execute("UPDATE users SET bio=? WHERE id=?", (bio,u["id"]))
        flash("Profilin güncellendi.", "success"); return redirect(url_for("profile"))
    return render_template("profile.html", profile_user=u)

@app.route("/leaderboard")
def leaderboard():
    with db() as con: rows=con.execute("SELECT username,xp FROM users ORDER BY xp DESC LIMIT 30").fetchall()
    return render_template("leaderboard.html", rows=rows)

@app.route("/api/xp", methods=["POST"])
@login_required
def add_xp():
    amount=min(max(int(request.json.get("amount",0)),0),25)
    with db() as con: con.execute("UPDATE users SET xp=xp+? WHERE id=?", (amount,session["uid"]))
    return jsonify(ok=True, xp=current_user()["xp"]+amount)

@app.route("/report", methods=["POST"])
@login_required
def report():
    target=request.form.get("target","")[:20]; reason=request.form.get("reason","")[:200]
    if target and reason:
        with db() as con: con.execute("INSERT INTO reports(reporter,target,reason) VALUES(?,?,?)",(current_user()["username"],target,reason))
        flash("Şikâyetin yöneticilere iletildi.", "success")
    return redirect(request.referrer or url_for("chat"))

@app.route("/admin")
@login_required
def admin():
    if not current_user()["is_admin"]:
        flash("Bu alan yalnızca yöneticilere açık.", "error"); return redirect(url_for("dashboard"))
    with db() as con:
        users=con.execute("SELECT id,username,xp,created_at FROM users ORDER BY id DESC").fetchall()
        reports=con.execute("SELECT * FROM reports ORDER BY id DESC LIMIT 50").fetchall()
    return render_template("admin.html", users=users, reports=reports)

@app.route("/admin/delete-user/<int:uid>", methods=["POST"])
@login_required
def delete_user(uid):
    if not current_user()["is_admin"]: return ("Forbidden",403)
    if uid==session["uid"]: flash("Kendi hesabını buradan silemezsin.", "error")
    else:
        with db() as con: con.execute("DELETE FROM users WHERE id=?",(uid,))
        flash("Kullanıcı silindi.", "success")
    return redirect(url_for("admin"))

@socketio.on("connect")
def connected():
    if "uid" not in session: return False
    join_room("lobby")

@socketio.on("chat_message")
def chat_message(data):
    u=current_user()
    if not u: return
    body=str((data or {}).get("body","")).strip()
    if not body or len(body)>500: return
    with db() as con:
        con.execute("INSERT INTO messages(username,body) VALUES(?,?)",(u["username"],body))
    emit("chat_message", {"username":u["username"],"body":body,"time":time.strftime("%H:%M")}, room="lobby")

if __name__=="__main__":
    socketio.run(app, host="0.0.0.0", port=int(os.environ.get("PORT",5000)), debug=False)
