from datetime import datetime
from bson import ObjectId
from app.db import get_db

def generate_po_number():
    db = get_db()
    if db is None:
        import random
        return f"PO-2026-{random.randint(1000, 9999)}"
    count = db.purchase_orders.count_documents({})
    # Attempt to find a unique PO number
    year = datetime.now().year
    po_num = f"PO-{year}-{count + 1:04d}"
    while db.purchase_orders.find_one({'po_number': po_num}):
        count += 1
        po_num = f"PO-{year}-{count + 1:04d}"
    return po_num

def create_po(quotation_id, vendor_name, amount, status='Sent'):
    db = get_db()
    if db is None:
        return None
    
    po_num = generate_po_number()
    po_doc = {
        'po_number': po_num,
        'quotation_id': ObjectId(quotation_id) if isinstance(quotation_id, str) else quotation_id,
        'vendor': vendor_name,
        'amount': float(amount),
        'status': status,
        'created_at': datetime.utcnow()
    }
    
    # Check if a PO already exists for this quotation
    existing = db.purchase_orders.find_one({'quotation_id': po_doc['quotation_id']})
    if existing:
        return existing
        
    result = db.purchase_orders.insert_one(po_doc)
    po_doc['_id'] = result.inserted_id
    return po_doc

def get_po_by_id(po_id):
    db = get_db()
    if db is None or not po_id:
        return None
    try:
        return db.purchase_orders.find_one({'_id': ObjectId(po_id) if isinstance(po_id, str) else po_id})
    except Exception:
        return None

def get_po_by_number(po_number):
    db = get_db()
    if db is None or not po_number:
        return None
    return db.purchase_orders.find_one({'po_number': po_number})

def get_all_pos(filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    return list(db.purchase_orders.find(filter_query).sort('created_at', -1))

def update_po_status(po_id, status):
    db = get_db()
    if db is None:
        return False
    try:
        db.purchase_orders.update_one(
            {'_id': ObjectId(po_id) if isinstance(po_id, str) else po_id},
            {'$set': {'status': status}}
        )
        return True
    except Exception:
        return False
