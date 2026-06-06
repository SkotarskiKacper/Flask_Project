from flask import g
import sqlite3
import base64

DATABASE = "databse.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users(
user_id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT NOT NULL,
authenticator TEXT NOT NULL,
joined_at TEXT NOT NULL DEFAULT (datetime('now')),
banned INTEGER NOT NULL DEFAULT 0 CHECK (banned in (0, 1))
);

CREATE TABLE IF NOT EXISTS posts(
post_id INTEGER PRIMARY KEY AUTOINCREMENT,
title TEXT DEFAULT NULL,
poster_id INTEGER NOT NULL,
poster TEXT NOT NULL,
parent INTEGER DEFAULT NULL,
content TEXT NOT NULL,
sv_tags TEXT DEFAULT NULL,
removed INTEGER NOT NULL DEFAULT 0 CHECK (removed in (0, 1)),
created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tags(
id INTEGER PRIMARY KEY AUTOINCREMENT,
name TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_banned_users ON users(banned);
CREATE INDEX IF NOT EXISTS idx_removed_posts ON posts(removed);
"""

def get_db():
    if "db" not in g:
        conn = sqlite3.connect(DATABASE)
        conn.row_factory = sqlite3.Row

        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db

def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()

def init_db_command(app):
    @app.cli.command("init-db")
    def _init_db_command():
        init_db()
        print("Database initialised")

def seed_db_command(app):
    @app.cli.command("seed-db")
    def _seed_db_command():
        
        db = get_db()

        howManyUsers = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

        if howManyUsers == 0:
            
            users = [
                ["Arti_2376",base64.b64encode(("Arti_2376:Password123").encode("utf-8"))], 
                ["Pajong_Szpjeg",base64.b64encode(("Pajong_Szpjeg:A").encode("utf-8"))]
            ]   
            
            db.executemany("INSERT INTO users(username,authenticator) VALUES (?, ?)", users)
            db.commit()
            print("added example users")

        howManyPosts = db.execute("SELECT COUNT(*) FROM posts").fetchone()[0]

        if howManyPosts == 0:
            
            posts = [
                ["Sample Post",1,"Sample Post","Arti_2376","test"], 
                ["My bodie is sodie",2,"woobaloo boogaloo mabaloo","Pajong_Szpjeg","rant random log"],
                ["I like jam sandwiches sprinkled with roasted salmon",1,"Will delete this later","Arti_2376","rant random"]
            ]   
            
            db.executemany("INSERT INTO posts(title, poster_id, content, poster, sv_tags) VALUES (?, ?, ?, ?, ?)", posts)
            db.commit()
            print("added example posts")

            comments = [
                ["Arti_2376",1,"What are you talking bout vro",2], 
                ["Pajong_Szpjeg",2,"SYBAU you nigger",2],
                ["Pajong_Szpjeg",2,"ew ur disgustang",3],
                ["Arti_2376",1,"yeah fuck you too",3]
            ]

            db.executemany("INSERT INTO posts(poster,poster_id,content,parent) VALUES (?, ?, ?, ?)", comments)
            db.commit()
            print("added example comments")

        howManyTags = db.execute("SELECT COUNT(*) FROM tags").fetchone()[0]

        if howManyTags ==0:
            
            tags=[["rant"],["random"],["log"],["test"]]
            db.executemany("INSERT INTO tags(name) VALUES (?)",tags)
            db.commit()
            print("added example tags")