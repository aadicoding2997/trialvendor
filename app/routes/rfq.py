from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from app.routes.auth import login_required, role_required
from app.models.rfq import create_rfq, get_all_rfqs, get_rfq_by_id, get_rfqs_for_vendor, delete_rfq
from app.models.vendor import get_all_vendors, get_vendor_by_id
from app.models.quotation import get_quotations_with_vendor_details
from app.models.activity import log_activity

rfq_bp = Blueprint('rfq', __name__)

@rfq_bp.route('/rfqs')
@login_required
def index():
    user_role = session.get('role')
    user_email = session.get('email')
    
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        rfqs_list = get_rfqs_for_vendor(vendor_id)
        # Precompute which ones have already been quoted by this vendor
        db = get_db_handle()
        from bson import ObjectId
        for rfq in rfqs_list:
            quote = db.quotations.find_one({'rfq_id': rfq['_id'], 'vendor_id': ObjectId(vendor_id)})
            rfq['quoted'] = quote is not None
            if quote:
                rfq['quote_status'] = quote['status']
    else:
        rfqs_list = get_all_rfqs()
        
    return render_template('rfq/index.html', rfqs=rfqs_list)

@rfq_bp.route('/rfqs/create', methods=['GET', 'POST'])
@login_required
@role_required('Procurement Officer')
def create():
    user_email = session.get('email')
    active_vendors = get_all_vendors({'status': 'Active'})
    
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        quantity = request.form.get('quantity', '0')
        deadline = request.form.get('deadline', '')
        assigned_vendors = request.form.getlist('assigned_vendors')
        
        if not title or not description or not quantity or not deadline or not assigned_vendors:
            flash("All fields, including assigning at least one vendor, are required.", "danger")
        else:
            rfq = create_rfq(title, description, quantity, deadline, assigned_vendors, user_email)
            if rfq:
                log_activity(f"Created RFQ: {title}", user_email)
                flash(f"RFQ '{title}' created and assigned successfully!", "success")
                return redirect(url_for('rfq.index'))
            else:
                flash("Error creating RFQ.", "danger")
                
    return render_template('rfq/create.html', vendors=active_vendors)

@rfq_bp.route('/rfqs/<rfq_id>')
@login_required
def detail(rfq_id):
    user_role = session.get('role')
    rfq = get_rfq_by_id(rfq_id)
    if not rfq:
        flash("RFQ not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    # Resolve vendor names for the assigned list
    vendors = []
    for v_id in rfq.get('assigned_vendors', []):
        vendor = get_vendor_by_id(v_id)
        if vendor:
            vendors.append(vendor)
            
    # Fetch quotations for this RFQ
    quotes = get_quotations_with_vendor_details(rfq_id)
    
    # Check if current vendor has submitted a quote
    has_quoted = False
    vendor_quote = None
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        for q in quotes:
            if str(q['vendor_id']) == vendor_id:
                has_quoted = True
                vendor_quote = q
                break
                
    return render_template(
        'rfq/detail.html',
        rfq=rfq,
        assigned_vendors_details=vendors,
        quotes=quotes,
        has_quoted=has_quoted,
        vendor_quote=vendor_quote
    )

@rfq_bp.route('/rfqs/delete/<rfq_id>', methods=['POST'])
@login_required
@role_required('Procurement Officer')
def delete(rfq_id):
    user_email = session.get('email')
    rfq = get_rfq_by_id(rfq_id)
    if rfq:
        success = delete_rfq(rfq_id)
        if success:
            log_activity(f"Deleted RFQ: {rfq['title']}", user_email)
            flash("RFQ and all related quotations deleted successfully.", "success")
        else:
            flash("Error deleting RFQ.", "danger")
    else:
        flash("RFQ not found.", "danger")
    return redirect(url_for('rfq.index'))

# Helper to avoid circular/direct imports
def get_db_handle():
    from app.db import get_db
    return get_db()
