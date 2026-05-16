"""
Shared Flask extensions – MongoDB client via PyMongo.
Importable by blueprints without circular imports.
"""
from pymongo import MongoClient

# Module-level client & db – initialised by init_app()
_client = None
_db = None


def init_app(app):
    """Initialise the MongoDB connection from Flask app config."""
    global _client, _db
    uri = app.config.get('MONGODB_URI', 'mongodb://localhost:27017/dqg_db')
    db_name = app.config.get('MONGODB_DB_NAME', 'dqg_db')

    _client = MongoClient(uri)
    _db = _client[db_name]

    # Quick connectivity test
    try:
        _client.admin.command('ping')
        print(f"[INFO] Connected to MongoDB: {db_name}")
    except Exception as e:
        print(f"[WARNING] MongoDB connection test failed: {e}")
        print("[WARNING] The app will attempt to reconnect on first query.")

    return _db


def get_db():
    """Return the MongoDB database instance."""
    if _db is None:
        raise RuntimeError("MongoDB not initialised. Call init_app(app) first.")
    return _db


def get_client():
    """Return the MongoClient instance."""
    return _client
