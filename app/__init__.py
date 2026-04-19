# /app/__init__.py
from flask import Flask
from flask_cors import CORS

def create_app():
    """Cria e configura a instância da aplicação Flask."""
    app = Flask(__name__)

    CORS(app)

    from .routes import tools
    app.register_blueprint(tools.bp)

    return app