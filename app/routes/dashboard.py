from flask import Blueprint, render_template, redirect, url_for, session
from app.routes.auth import login_required
from app.db import get_db
from app.models.activity import get_recent_logs
from app.models.rfq import get_all_rfqs
from app.models.approval import get_pending_approvals
from app.models.po import get_all_pos
from app.models.invoice import get_all_invoices

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@dashboard_bp.route('/dashboard')
@login_required
def index():
    db = get_db()
    if db is None:
        return "Database Connection Error", 500
        
    user_role = session.get('role')
    user_email = session.get('email')
    
    # Base Stats queries
    rfq_count_query = {}
    po_count_query = {}
    invoice_count_query = {}
    
    # Adjust dashboard content based on roles if needed
    if user_role == 'Vendor':
        # Vendors see stats relative to them
        vendor_id = session.get('vendor_id')
        from bson import ObjectId
        v_oid = ObjectId(vendor_id) if vendor_id else None
        rfq_count_query = {'assigned_vendors': v_oid}
        po_count_query = {'quotation_id': {'$in': [q['_id'] for q in db.quotations.find({'vendor_id': v_oid})]}}
        invoice_count_query = {'purchase_order_id': {'$in': [po['_id'] for po in db.purchase_orders.find(po_count_query)]}}
        
    active_rfqs_count = db.rfqs.count_documents({**rfq_count_query, 'status': {'$in': ['Open', 'Under Review']}})
    pending_approvals_count = db.approvals.count_documents({'status': 'Pending'})
    po_count = db.purchase_orders.count_documents(po_count_query)
    
    # Total invoice value and count
    invoices_cursor = db.invoices.find(invoice_count_query)
    total_spent = sum(inv['total'] for inv in invoices_cursor)
    invoice_count = db.invoices.count_documents(invoice_count_query)
    
    # Lists for layout
    recent_logs = get_recent_logs(5)
    
    # Fetch lists for tables
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        from app.models.rfq import get_rfqs_for_vendor
        active_rfqs = [r for r in get_rfqs_for_vendor(vendor_id) if r['status'] in ['Open', 'Under Review']][:5]
        pending_approvals = []
        recent_pos = db.purchase_orders.find(po_count_query).sort('created_at', -1).limit(5)
        recent_invoices = db.invoices.find(invoice_count_query).sort('created_at', -1).limit(5)
    else:
        active_rfqs = db.rfqs.find({'status': {'$in': ['Open', 'Under Review']}}).sort('created_at', -1).limit(5)
        pending_approvals = get_pending_approvals()[:5]
        recent_pos = db.purchase_orders.find().sort('created_at', -1).limit(5)
        recent_invoices = db.invoices.find().sort('created_at', -1).limit(5)
        
    # Standard lists conversion to python list of dicts
    active_rfqs = list(active_rfqs)
    recent_pos = list(recent_pos)
    recent_invoices = list(recent_invoices)
    
    # Format date strings for rendering
    for rfq in active_rfqs:
        rfq['created_at_str'] = rfq['created_at'].strftime('%Y-%m-%d')
    for po in recent_pos:
        po['created_at_str'] = po['created_at'].strftime('%Y-%m-%d')
    for inv in recent_invoices:
        inv['created_at_str'] = inv['created_at'].strftime('%Y-%m-%d')
        
    return render_template(
        'dashboard/index.html',
        active_rfqs_count=active_rfqs_count,
        pending_approvals_count=pending_approvals_count,
        po_count=po_count,
        invoice_count=invoice_count,
        total_spent=total_spent,
        recent_logs=recent_logs,
        active_rfqs=active_rfqs,
        pending_approvals=pending_approvals,
        recent_pos=recent_pos,
        recent_invoices=recent_invoices
    )
