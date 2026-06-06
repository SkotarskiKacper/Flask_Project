
#Set-ExecutionPolicy Unrestricted -Scope Process
#python -m venv venv
#.\venv\scripts\activate
#pip install flask
#python app.py

#flask --app app.py run --debug

import secrets

from flask import Flask
from web.routes import web
from api.routes import api
from db.init import init_db_command, seed_db_command, get_db

app=Flask(__name__)
app.secret_key=secrets.token_urlsafe(16)

app.register_blueprint(web)
app.register_blueprint(api, url_prefix="/api")

if __name__=="__main__":
    app.run(debug=True)