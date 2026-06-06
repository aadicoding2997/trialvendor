from pymongo import MongoClient
import mongomock
from flask import current_app
import os

db = None
client = None
is_mock = False

def init_db(app):
    global db, client, is_mock
    try:
        # Use a short timeout of 2 seconds for server selection
        app.logger.info("Attempting to connect to MongoDB...")
        client = MongoClient(app.config['MONGO_URI'], serverSelectionTimeoutMS=2000)
        # Test connection
        client.admin.command('ping')
        db = client[app.config['DB_NAME']]
        is_mock = False
        app.logger.info("Connected to MongoDB successfully!")
    except Exception as e:
        app.logger.warning(f"Could not connect to MongoDB: {e}. Falling back to in-memory mongomock.")
        try:
            client = mongomock.MongoClient()
            db = client[app.config['DB_NAME']]
            is_mock = True
            
            # Seed the mock database immediately
            app.logger.info("Seeding in-memory database with presentation data...")
            from seed import seed_db
            seed_db(db)
            app.logger.info("In-memory database seeded successfully!")
        except Exception as mock_err:
            app.logger.error(f"Error initializing mongomock: {mock_err}")
            db = None

def get_db():
    global db
    if db is None:
        try:
            # Fallback connection if init_db was skipped
            client = mongomock.MongoClient()
            db = client['vendorbridge']
            from seed import seed_db
            seed_db(db)
        except Exception:
            pass
    return db
