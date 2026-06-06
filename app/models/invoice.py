from datetime import datetime
from bson import ObjectId
from app.db import get_db

def generate_invoice_number():
    db = get_db()
    if db is None:
        import random
        return f"INV-2026-{random.randint(1000, 9999)}"
    count = db.invoices.count_documents({})
    year = datetime.now().year
    inv_num = f"INV-{year}-{count + 1:04d}"
    while db.invoices.find_one({'invoice_number': inv_num}):
        count += 1
        inv_num = f"INV-{year}-{count + 1:04d}"
    return inv_num

def create_invoice(purchase_order_id, subtotal, status='Pending'):
    db = get_db()
    if db is None:
        return None
    
    inv_num = generate_invoice_number()
    subtotal = float(subtotal)
    gst = round(subtotal * 0.18, 2)
    total = round(subtotal + gst, 2)
    
    invoice_doc = {
        'invoice_number': inv_num,
        'purchase_order_id': ObjectId(purchase_order_id) if isinstance(purchase_order_id, str) else purchase_order_id,
        'subtotal': subtotal,
        'gst': gst,
        'total': total,
        'status': status,
        'created_at': datetime.utcnow()
    }
    
    # Check if an invoice already exists for this PO
    existing = db.invoices.find_one({'purchase_order_id': invoice_doc['purchase_order_id']})
    if existing:
        return existing
        
    result = db.invoices.insert_one(invoice_doc)
    invoice_doc['_id'] = result.inserted_id
    
    # Update PO status to 'Invoiced'
    from app.models.po import update_po_status
    update_po_status(purchase_order_id, 'Invoiced')
    
    return invoice_doc

def get_invoice_by_id(invoice_id):
    db = get_db()
    if db is None or not invoice_id:
        return None
    try:
        return db.invoices.find_one({'_id': ObjectId(invoice_id) if isinstance(invoice_id, str) else invoice_id})
    except Exception:
        return None

def get_invoice_by_po(purchase_order_id):
    db = get_db()
    if db is None or not purchase_order_id:
        return None
    try:
        return db.invoices.find_one({'purchase_order_id': ObjectId(purchase_order_id) if isinstance(purchase_order_id, str) else purchase_order_id})
    except Exception:
        return None

def get_all_invoices(filter_query=None):
    db = get_db()
    if db is None:
        return []
    if filter_query is None:
        filter_query = {}
    return list(db.invoices.find(filter_query).sort('created_at', -1))

def update_invoice_status(invoice_id, status):
    db = get_db()
    if db is None:
        return False
    try:
        db.invoices.update_one(
            {'_id': ObjectId(invoice_id) if isinstance(invoice_id, str) else invoice_id},
            {'$set': {'status': status}}
        )
        return True
    except Exception:
        return False
