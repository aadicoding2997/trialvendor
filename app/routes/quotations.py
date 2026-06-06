from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from app.routes.auth import login_required, role_required
from app.models.quotation import create_quotation, get_quotation_by_id, get_quotations_for_vendor, get_quotations_for_rfq, get_quotations_with_vendor_details, update_quotation_status
from app.models.rfq import get_rfq_by_id, update_rfq_status
from app.models.vendor import get_vendor_by_id
from app.models.approval import create_approval_request
from app.models.activity import log_activity
from app.db import get_db
from bson import ObjectId

quotations_bp = Blueprint('quotations', __name__)

@quotations_bp.route('/quotations')
@login_required
def index():
    user_role = session.get('role')
    db = get_db()
    
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        quotes = get_quotations_for_vendor(vendor_id)
        # Resolve RFQ titles for Vendor view
        for q in quotes:
            rfq = get_rfq_by_id(q['rfq_id'])
            q['rfq_title'] = rfq['title'] if rfq else "Unknown RFQ"
            q['rfq_status'] = rfq['status'] if rfq else "Unknown"
    else:
        # Internal users see all quotations grouped or listed
        quotes = list(db.quotations.find().sort('submitted_at', -1))
        for q in quotes:
            rfq = get_rfq_by_id(q['rfq_id'])
            q['rfq_title'] = rfq['title'] if rfq else "Unknown RFQ"
            vendor = get_vendor_by_id(q['vendor_id'])
            q['company_name'] = vendor['company_name'] if vendor else "Unknown Vendor"
            
    return render_template('quotations/index.html', quotes=quotes)

@quotations_bp.route('/rfqs/<rfq_id>/quote', methods=['GET', 'POST'])
@login_required
@role_required('Vendor')
def portal(rfq_id):
    vendor_id = session.get('vendor_id')
    user_email = session.get('email')
    
    rfq = get_rfq_by_id(rfq_id)
    if not rfq:
        flash("RFQ not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    # Verify vendor assignment
    if ObjectId(vendor_id) not in rfq.get('assigned_vendors', []):
        flash("You are not authorized to submit quotations for this RFQ.", "danger")
        return redirect(url_for('rfq.index'))
        
    if rfq['status'] != 'Open':
        flash("Quotations are no longer accepted for this RFQ.", "warning")
        return redirect(url_for('rfq.detail', rfq_id=rfq_id))
        
    # Get existing quote if any
    db = get_db()
    existing_quote = db.quotations.find_one({'rfq_id': ObjectId(rfq_id), 'vendor_id': ObjectId(vendor_id)})
    
    if request.method == 'POST':
        price = request.form.get('price', '').strip()
        delivery_days = request.form.get('delivery_days', '').strip()
        notes = request.form.get('notes', '').strip()
        
        if not price or not delivery_days:
            flash("Price and Delivery Days are required.", "danger")
        else:
            quote = create_quotation(rfq_id, vendor_id, price, delivery_days, notes)
            if quote:
                log_activity(f"Submitted quote for RFQ '{rfq['title']}' (₹{price})", user_email)
                flash("Quotation submitted successfully!", "success")
                return redirect(url_for('rfq.detail', rfq_id=rfq_id))
            else:
                flash("Error submitting quotation.", "danger")
                
    return render_template('quotations/portal.html', rfq=rfq, quote=existing_quote)

@quotations_bp.route('/rfqs/<rfq_id>/compare')
@login_required
@role_required('Procurement Officer')
def compare(rfq_id):
    rfq = get_rfq_by_id(rfq_id)
    if not rfq:
        flash("RFQ not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    quotes = get_quotations_with_vendor_details(rfq_id)
    
    # Sort order
    sort_by = request.args.get('sort', 'price') # 'price' or 'delivery'
    if sort_by == 'price':
        quotes = sorted(quotes, key=lambda x: x['price'])
    elif sort_by == 'delivery':
        quotes = sorted(quotes, key=lambda x: x['delivery_days'])
        
    # Highlight lowest price index
    lowest_price = min([q['price'] for q in quotes]) if quotes else None
    
    # Check if a recommended badge can be added: based on: price + delivery + rating.
    # Score = (price / min_price) + (delivery / min_delivery) - (rating / 5) * weight
    # Let's simple recommendation: lowest price.
    for q in quotes:
        q['is_lowest_price'] = (q['price'] == lowest_price)
        
    return render_template('quotations/compare.html', rfq=rfq, quotes=quotes, sort_by=sort_by)

@quotations_bp.route('/quotations/select/<quote_id>', methods=['POST'])
@login_required
@role_required('Procurement Officer')
def select(quote_id):
    user_email = session.get('email')
    quote = get_quotation_by_id(quote_id)
    if not quote:
        flash("Quotation not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    rfq = get_rfq_by_id(quote['rfq_id'])
    if not rfq:
        flash("RFQ associated with quotation not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    # Reset all quotations for this RFQ to 'Submitted' and this one to 'Selected'
    db = get_db()
    db.quotations.update_many({'rfq_id': quote['rfq_id']}, {'$set': {'status': 'Rejected'}})
    update_quotation_status(quote_id, 'Selected')
    
    # Create Approval Request for manager
    appr = create_approval_request(quote_id)
    
    # Update RFQ status to 'Under Review'
    update_rfq_status(quote['rfq_id'], 'Under Review')
    
    vendor = get_vendor_by_id(quote['vendor_id'])
    v_name = vendor['company_name'] if vendor else "Vendor"
    
    log_activity(f"Selected quotation by {v_name} for RFQ '{rfq['title']}' and sent for approval", user_email)
    flash("Quotation selected! Sent to Manager for review/approval.", "success")
    return redirect(url_for('rfq.detail', rfq_id=str(quote['rfq_id'])))
