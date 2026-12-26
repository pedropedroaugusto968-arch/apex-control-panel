import os
import secrets
import sqlite3

from flask import Flask, g, jsonify, request, send_file, session
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_SAMESITE="Strict", DB="painel.db",
                  ADMIN_HASH=generate_password_hash(os.environ.get("ADMIN_PASSWORD") or secrets.token_hex(16)))

ESQUEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS ferramentas(id INTEGER PRIMARY KEY, nome TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS usuarios(id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS licencas(id INTEGER PRIMARY KEY, chave TEXT UNIQUE, ativa INTEGER DEFAULT 1,
  usuario_id INTEGER NOT NULL REFERENCES usuarios(id), ferramenta_id INTEGER NOT NULL REFERENCES ferramentas(id));
"""
CAMPOS = {"ferramentas": ("nome",), "usuarios": ("nome", "email"), "licencas": ("usuario_id", "ferramenta_id")}


def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DB"])
        g.db.row_factory = sqlite3.Row
        g.db.executescript(ESQUEMA)
    return g.db


@app.teardown_appcontext
def fechar(_):
    if "db" in g:
        g.db.close()


@app.before_request
def proteger():
    if request.path.startswith("/api/") and request.path != "/api/login" and not session.get("admin"):
        return jsonify(erro="Faça login"), 401


@app.get("/")
def inicio():
    return send_file("index.html")


@app.get("/app.js")
def script():
    return send_file("app.js")


@app.get("/style.css")
def estilo():
    return send_file("style.css")


@app.post("/api/login")
def login():
    senha = str((request.get_json(silent=True) or {}).get("senha", ""))
    if not check_password_hash(app.config["ADMIN_HASH"], senha):
        return jsonify(erro="Senha incorreta"), 401
    session["admin"] = True
    return jsonify(ok=True)


@app.get("/api/dados")
def dados():
    q = lambda sql: [dict(r) for r in db().execute(sql)]
    return jsonify(
        ferramentas=q("SELECT * FROM ferramentas"),
        usuarios=q("SELECT * FROM usuarios"),
        licencas=q("SELECT l.id,l.chave,l.ativa,u.nome usuario,f.nome ferramenta FROM licencas l "
                   "JOIN usuarios u ON u.id=l.usuario_id JOIN ferramentas f ON f.id=l.ferramenta_id"))


@app.post("/api/<tabela>")
def criar(tabela):
    if tabela not in CAMPOS:
        return jsonify(erro="Não encontrado"), 404
    corpo = request.get_json(silent=True) or {}
    valores = {c: str(corpo.get(c, "")).strip() for c in CAMPOS[tabela]}
    if not all(valores.values()):
        return jsonify(erro="Preencha todos os campos"), 400
    if tabela == "licencas":
        valores["chave"] = "APEX-" + secrets.token_hex(8).upper()
    sql = f"INSERT INTO {tabela}({','.join(valores)}) VALUES({','.join('?' * len(valores))})"
    try:
        with db():
            db().execute(sql, list(valores.values()))
    except sqlite3.IntegrityError:
        return jsonify(erro="Registro duplicado ou inválido"), 400
    return jsonify(ok=True), 201


@app.post("/api/licencas/<int:ident>/alternar")
def alternar(ident):
    with db():
        db().execute("UPDATE licencas SET ativa=1-ativa WHERE id=?", (ident,))
    return jsonify(ok=True)


if __name__ == "__main__":
    senha = input("Crie a senha de administrador desta sessão: ")
    app.config["ADMIN_HASH"] = generate_password_hash(senha)
    app.run()
