from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from app.db import get_db

def create_user(name, email, password, role, phone="", address="", country="", additional_info="", vendor_id=None):
    db = get_db()
    if db is None:
        return None
    
    password_hash = generate_password_hash(password)
    user_doc = {
        'name': name,
        'email': email.lower().strip(),
        'password_hash': password_hash,
        'role': role,
        'phone': phone,
        'address': address,
        'country': country,
        'additional_info': additional_info
    }
    if vendor_id:
        user_doc['vendor_id'] = ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id
        
    result = db.users.insert_one(user_doc)
    user_doc['_id'] = result.inserted_id
    return user_doc

def get_user_by_email(email):
    db = get_db()
    if db is None or not email:
        return None
    return db.users.find_one({'email': email.lower().strip()})

def get_user_by_id(user_id):
    db = get_db()
    if db is None or not user_id:
        return None
    try:
        return db.users.find_one({'_id': ObjectId(user_id) if isinstance(user_id, str) else user_id})
    except Exception:
        return None

def verify_user_password(email, password):
    user = get_user_by_email(email)
    if not user:
        return False
    return check_password_hash(user['password_hash'], password)

def get_all_users():
    db = get_db()
    if db is None:
        return []
    return list(db.users.find())

def delete_user(user_id):
    db = get_db()
    if db is None:
        return False
    try:
        db.users.delete_one({'_id': ObjectId(user_id) if isinstance(user_id, str) else user_id})
        return True
    except Exception:
        return False

def update_user_role(user_id, role):
    db = get_db()
    if db is None:
        return False
    try:
        db.users.update_one(
            {'_id': ObjectId(user_id) if isinstance(user_id, str) else user_id},
            {'$set': {'role': role}}
        )
        return True
    except Exception:
        return False
