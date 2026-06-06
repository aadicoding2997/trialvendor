from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from app.routes.auth import login_required, role_required
from app.models.approval import get_approval_by_id, get_pending_approvals, get_all_approvals, update_approval
from app.models.quotation import update_quotation_status, get_quotation_by_id
from app.models.rfq import update_rfq_status, get_rfq_by_id
from app.models.vendor import get_vendor_by_id
from app.models.activity import log_activity
from app.db import get_db
from bson import ObjectId

approvals_bp = Blueprint('approvals', __name__)

@approvals_bp.route('/approvals')
@login_required
@role_required('Manager', 'Procurement Officer')
def index():
    user_role = session.get('role')
    
    if user_role == 'Manager':
        # Managers primarily focus on Pending requests, but can view history
        pending_list = get_pending_approvals()
        all_list = get_all_approvals()
        # Filter out pending from the 'all' list for a history view
        history_list = [a for a in all_list if a['status'] != 'Pending']
    else:
        # Procurement Officers see everything
        pending_list = [a for a in get_all_approvals() if a['status'] == 'Pending']
        history_list = [a for a in get_all_approvals() if a['status'] != 'Pending']
        
    return render_template(
        'approvals/index.html',
        pending=pending_list,
        history=history_list
    )

@approvals_bp.route('/approvals/review/<approval_id>', methods=['GET', 'POST'])
@login_required
@role_required('Manager')
def review(approval_id):
    user_email = session.get('email')
    manager_id = session.get('user_id')
    
    # Resolve approval details
    db = get_db()
    appr = db.approvals.find_one({'_id': ObjectId(approval_id)})
    if not appr:
        flash("Approval request not found.", "danger")
        return redirect(url_for('approvals.index'))
        
    quote = get_quotation_by_id(appr['quotation_id'])
    if not quote:
        flash("Quotation not found.", "danger")
        return redirect(url_for('approvals.index'))
        
    rfq = get_rfq_by_id(quote['rfq_id'])
    vendor = get_vendor_by_id(quote['vendor_id'])
    
    if request.method == 'POST':
        action = request.form.get('action', '').strip() # 'Approve' or 'Reject'
        remarks = request.form.get('remarks', '').strip()
        
        if not action or action not in ['Approve', 'Reject']:
            flash("Invalid action selected.", "danger")
            return redirect(url_for('approvals.review', approval_id=approval_id))
            
        status = 'Approved' if action == 'Approve' else 'Rejected'
        
        # 1. Update approvals collection
        update_approval(approval_id, manager_id, status, remarks)
        
        # 2. Update quotation status
        update_quotation_status(quote['_id'], status)
        
        # 3. Update RFQ status
        if status == 'Approved':
            update_rfq_status(rfq['_id'], 'Approved')
            flash("Procurement request approved successfully!", "success")
            log_activity(f"Approved quotation by {vendor['company_name']} for RFQ '{rfq['title']}'", user_email)
        else:
            # Revert RFQ to Open so other quotes can be compared/added
            update_rfq_status(rfq['_id'], 'Open')
            flash("Procurement request rejected. RFQ reopened.", "warning")
            log_activity(f"Rejected quotation by {vendor['company_name']} for RFQ '{rfq['title']}'", user_email)
            
        return redirect(url_for('approvals.index'))
        
    return render_template(
        'approvals/review.html',
        approval=appr,
        quote=quote,
        rfq=rfq,
        vendor=vendor
    )
