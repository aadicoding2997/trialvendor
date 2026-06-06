from datetime import datetime
from app.db import get_db

def log_activity(action, user_identity):
    db = get_db()
    if db is None:
        return None
    log_doc = {
        'action': action,
        'user': user_identity,
        'timestamp': datetime.utcnow()
    }
    try:
        db.activity_logs.insert_one(log_doc)
        return log_doc
    except Exception:
        return None

def get_recent_logs(limit=20, filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    try:
        return list(db.activity_logs.find(filter_query).sort('timestamp', -1).limit(limit))
    except Exception:
        return []
        
def get_all_logs(filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    try:
        return list(db.activity_logs.find(filter_query).sort('timestamp', -1))
    except Exception:
        return []
