from datetime import datetime
from bson import ObjectId
from app.db import get_db

def create_approval_request(quotation_id, status='Pending', remarks=''):
    db = get_db()
    if db is None:
        return None
    
    approval_doc = {
        'quotation_id': ObjectId(quotation_id) if isinstance(quotation_id, str) else quotation_id,
        'manager_id': None, # Assigned when a manager approves/rejects
        'status': status,
        'remarks': remarks,
        'timestamp': datetime.utcnow()
    }
    
    # Check if an approval request already exists for this quotation
    existing = db.approvals.find_one({'quotation_id': approval_doc['quotation_id']})
    if existing:
        db.approvals.update_one({'_id': existing['_id']}, {'$set': {
            'status': status,
            'remarks': remarks,
            'manager_id': None,
            'timestamp': approval_doc['timestamp']
        }})
        approval_doc['_id'] = existing['_id']
        return approval_doc
        
    result = db.approvals.insert_one(approval_doc)
    approval_doc['_id'] = result.inserted_id
    return approval_doc

def get_approval_by_id(approval_id):
    db = get_db()
    if db is None or not approval_id:
        return None
    try:
        return db.approvals.find_one({'_id': ObjectId(approval_id) if isinstance(approval_id, str) else approval_id})
    except Exception:
        return None

def get_approval_by_quotation(quotation_id):
    db = get_db()
    if db is None or not quotation_id:
        return None
    try:
        return db.approvals.find_one({'quotation_id': ObjectId(quotation_id) if isinstance(quotation_id, str) else quotation_id})
    except Exception:
        return None

def get_pending_approvals():
    db = get_db()
    if db is None:
        return []
    approvals = list(db.approvals.find({'status': 'Pending'}))
    
    # Resolve quotation, vendor and RFQ details for the UI
    from app.models.quotation import get_quotation_by_id
    from app.models.vendor import get_vendor_by_id
    from app.models.rfq import get_rfq_by_id
    
    resolved_approvals = []
    for appr in approvals:
        quote = get_quotation_by_id(appr['quotation_id'])
        if quote:
            appr['quotation'] = quote
            vendor = get_vendor_by_id(quote['vendor_id'])
            appr['vendor'] = vendor
            rfq = get_rfq_by_id(quote['rfq_id'])
            appr['rfq'] = rfq
            resolved_approvals.append(appr)
    return resolved_approvals

def get_all_approvals():
    db = get_db()
    if db is None:
        return []
    approvals = list(db.approvals.find().sort('timestamp', -1))
    
    # Resolve quotation, vendor and RFQ details for the UI
    from app.models.quotation import get_quotation_by_id
    from app.models.vendor import get_vendor_by_id
    from app.models.rfq import get_rfq_by_id
    
    resolved_approvals = []
    for appr in approvals:
        quote = get_quotation_by_id(appr['quotation_id'])
        if quote:
            appr['quotation'] = quote
            vendor = get_vendor_by_id(quote['vendor_id'])
            appr['vendor'] = vendor
            rfq = get_rfq_by_id(quote['rfq_id'])
            appr['rfq'] = rfq
            resolved_approvals.append(appr)
    return resolved_approvals

def update_approval(approval_id, manager_id, status, remarks):
    db = get_db()
    if db is None:
        return False
    try:
        db.approvals.update_one(
            {'_id': ObjectId(approval_id) if isinstance(approval_id, str) else approval_id},
            {'$set': {
                'manager_id': ObjectId(manager_id) if isinstance(manager_id, str) else manager_id,
                'status': status,
                'remarks': remarks,
                'timestamp': datetime.utcnow()
            }}
        )
        return True
    except Exception:
        return False
