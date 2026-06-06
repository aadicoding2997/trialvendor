from datetime import datetime
from bson import ObjectId
from app.db import get_db

def create_quotation(rfq_id, vendor_id, price, delivery_days, notes="", status='Submitted'):
    db = get_db()
    if db is None:
        return None
    
    quote_doc = {
        'rfq_id': ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id,
        'vendor_id': ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id,
        'price': float(price),
        'delivery_days': int(delivery_days),
        'notes': notes,
        'status': status,
        'submitted_at': datetime.utcnow()
    }
    
    # Check if quotation already exists for this vendor and rfq. If so, update it.
    existing = db.quotations.find_one({'rfq_id': quote_doc['rfq_id'], 'vendor_id': quote_doc['vendor_id']})
    if existing:
        db.quotations.update_one({'_id': existing['_id']}, {'$set': {
            'price': quote_doc['price'],
            'delivery_days': quote_doc['delivery_days'],
            'notes': quote_doc['notes'],
            'status': 'Submitted', # Reset status on update
            'submitted_at': quote_doc['submitted_at']
        }})
        quote_doc['_id'] = existing['_id']
        return quote_doc

    result = db.quotations.insert_one(quote_doc)
    quote_doc['_id'] = result.inserted_id
    return quote_doc

def get_quotation_by_id(quote_id):
    db = get_db()
    if db is None or not quote_id:
        return None
    try:
        return db.quotations.find_one({'_id': ObjectId(quote_id) if isinstance(quote_id, str) else quote_id})
    except Exception:
        return None

def get_quotations_for_rfq(rfq_id):
    db = get_db()
    if db is None:
        return []
    try:
        rfq_oid = ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id
        return list(db.quotations.find({'rfq_id': rfq_oid}).sort('price', 1))
    except Exception:
        return []

def get_quotations_for_vendor(vendor_id):
    db = get_db()
    if db is None:
        return []
    try:
        vendor_oid = ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id
        return list(db.quotations.find({'vendor_id': vendor_oid}).sort('submitted_at', -1))
    except Exception:
        return []

def update_quotation_status(quote_id, status):
    db = get_db()
    if db is None:
        return False
    try:
        db.quotations.update_one(
            {'_id': ObjectId(quote_id) if isinstance(quote_id, str) else quote_id},
            {'$set': {'status': status}}
        )
        return True
    except Exception:
        return False

def get_quotations_with_vendor_details(rfq_id):
    db = get_db()
    if db is None:
        return []
    quotes = get_quotations_for_rfq(rfq_id)
    from app.models.vendor import get_vendor_by_id
    for q in quotes:
        vendor = get_vendor_by_id(q['vendor_id'])
        if vendor:
            q['company_name'] = vendor['company_name']
            q['gst_number'] = vendor['gst_number']
            q['category'] = vendor['category']
            q['contact'] = vendor['contact']
            q['rating'] = vendor['rating']
            q['vendor_status'] = vendor['status']
        else:
            q['company_name'] = "Unknown Vendor"
            q['rating'] = 0.0
            q['vendor_status'] = "Inactive"
    return quotes
