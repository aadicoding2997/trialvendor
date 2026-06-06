from bson import ObjectId
from app.db import get_db

def create_vendor(company_name, gst_number, category, contact, rating=0.0, status='Active'):
    db = get_db()
    if db is None:
        return None
    vendor_doc = {
        'company_name': company_name,
        'gst_number': gst_number,
        'category': category,
        'contact': contact,
        'rating': float(rating),
        'status': status
    }
    result = db.vendors.insert_one(vendor_doc)
    vendor_doc['_id'] = result.inserted_id
    return vendor_doc

def get_vendor_by_id(vendor_id):
    db = get_db()
    if db is None or not vendor_id:
        return None
    try:
        return db.vendors.find_one({'_id': ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id})
    except Exception:
        return None

def get_all_vendors(filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    return list(db.vendors.find(filter_query))

def update_vendor(vendor_id, update_data):
    db = get_db()
    if db is None:
        return False
    try:
        if 'rating' in update_data:
            update_data['rating'] = float(update_data['rating'])
        db.vendors.update_one(
            {'_id': ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id},
            {'$set': update_data}
        )
        return True
    except Exception:
        return False

def delete_vendor(vendor_id):
    db = get_db()
    if db is None:
        return False
    try:
        db.vendors.delete_one({'_id': ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id})
        return True
    except Exception:
        return False
