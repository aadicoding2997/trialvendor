from datetime import datetime
from bson import ObjectId
from app.db import get_db

def create_rfq(title, description, quantity, deadline, assigned_vendors, created_by, status='Open'):
    db = get_db()
    if db is None:
        return None
    
    # Ensure assigned_vendors are ObjectIds
    vendor_ids = []
    for v_id in assigned_vendors:
        if v_id:
            vendor_ids.append(ObjectId(v_id) if isinstance(v_id, str) else v_id)
            
    rfq_doc = {
        'title': title,
        'description': description,
        'quantity': int(quantity),
        'deadline': deadline,
        'assigned_vendors': vendor_ids,
        'status': status,
        'created_by': created_by,
        'created_at': datetime.utcnow()
    }
    result = db.rfqs.insert_one(rfq_doc)
    rfq_doc['_id'] = result.inserted_id
    return rfq_doc

def get_rfq_by_id(rfq_id):
    db = get_db()
    if db is None or not rfq_id:
        return None
    try:
        return db.rfqs.find_one({'_id': ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id})
    except Exception:
        return None

def get_all_rfqs(filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    return list(db.rfqs.find(filter_query).sort('created_at', -1))

def get_rfqs_for_vendor(vendor_id):
    db = get_db()
    if db is None:
        return []
    v_oid = ObjectId(vendor_id) if isinstance(vendor_id, str) else vendor_id
    return list(db.rfqs.find({'assigned_vendors': v_oid}).sort('created_at', -1))

def update_rfq_status(rfq_id, status):
    db = get_db()
    if db is None:
        return False
    try:
        db.rfqs.update_one(
            {'_id': ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id},
            {'$set': {'status': status}}
        )
        return True
    except Exception:
        return False
        
def update_rfq(rfq_id, update_data):
    db = get_db()
    if db is None:
        return False
    try:
        if 'quantity' in update_data:
            update_data['quantity'] = int(update_data['quantity'])
        if 'assigned_vendors' in update_data:
            update_data['assigned_vendors'] = [ObjectId(v_id) if isinstance(v_id, str) else v_id for v_id in update_data['assigned_vendors']]
        db.rfqs.update_one(
            {'_id': ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id},
            {'$set': update_data}
        )
        return True
    except Exception:
        return False
        
def delete_rfq(rfq_id):
    db = get_db()
    if db is None:
        return False
    try:
        db.rfqs.delete_one({'_id': ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id})
        # Delete associated quotations and approvals too
        rfq_oid = ObjectId(rfq_id) if isinstance(rfq_id, str) else rfq_id
        quotes = list(db.quotations.find({'rfq_id': rfq_oid}))
        q_ids = [q['_id'] for q in quotes]
        db.quotations.delete_many({'rfq_id': rfq_oid})
        db.approvals.delete_many({'quotation_id': {'$in': q_ids}})
        return True
    except Exception:
        return False
