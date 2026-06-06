from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from app.routes.auth import login_required, role_required
from app.models.po import create_po, get_po_by_id, get_all_pos, update_po_status
from app.models.invoice import create_invoice, get_invoice_by_id, get_all_invoices, get_invoice_by_po, update_invoice_status
from app.models.quotation import get_quotation_by_id, update_quotation_status
from app.models.rfq import update_rfq_status, get_rfq_by_id
from app.models.vendor import get_vendor_by_id
from app.models.activity import log_activity
from app.db import get_db
from bson import ObjectId

po_invoice_bp = Blueprint('po_invoice', __name__)

@po_invoice_bp.route('/purchase-orders')
@login_required
def index_po():
    user_role = session.get('role')
    
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        vendor = get_vendor_by_id(vendor_id)
        v_name = vendor['company_name'] if vendor else ""
        pos = get_all_pos({'vendor': v_name})
    else:
        pos = get_all_pos()
        
    return render_template('po_invoice/index_po.html', pos=pos)

@po_invoice_bp.route('/purchase-orders/generate/<quote_id>', methods=['POST'])
@login_required
@role_required('Procurement Officer')
def generate_po(quote_id):
    user_email = session.get('email')
    
    quote = get_quotation_by_id(quote_id)
    if not quote:
        flash("Quotation not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    if quote['status'] != 'Approved':
        flash("Only approved quotations can be converted to Purchase Orders.", "warning")
        return redirect(url_for('rfq.detail', rfq_id=str(quote['rfq_id'])))
        
    rfq = get_rfq_by_id(quote['rfq_id'])
    vendor = get_vendor_by_id(quote['vendor_id'])
    if not vendor or not rfq:
        flash("Vendor or RFQ details not found.", "danger")
        return redirect(url_for('rfq.index'))
        
    # Generate PO
    po = create_po(
        quotation_id=quote_id,
        vendor_name=vendor['company_name'],
        amount=quote['price']
    )
    
    if po:
        # Update RFQ status to 'PO Generated'
        update_rfq_status(rfq['_id'], 'PO Generated')
        log_activity(f"Generated Purchase Order {po['po_number']} for RFQ '{rfq['title']}'", user_email)
        flash(f"Purchase Order {po['po_number']} generated successfully!", "success")
        return redirect(url_for('po_invoice.detail_po', po_id=str(po['_id'])))
    else:
        flash("Error generating Purchase Order.", "danger")
        return redirect(url_for('rfq.detail', rfq_id=str(rfq['_id'])))

@po_invoice_bp.route('/purchase-orders/<po_id>')
@login_required
def detail_po(po_id):
    po = get_po_by_id(po_id)
    if not po:
        flash("Purchase Order not found.", "danger")
        return redirect(url_for('po_invoice.index_po'))
        
    quote = get_quotation_by_id(po['quotation_id'])
    rfq = get_rfq_by_id(quote['rfq_id']) if quote else None
    
    # Check if invoice exists for this PO
    invoice = get_invoice_by_po(po_id)
    
    return render_template('po_invoice/detail_po.html', po=po, rfq=rfq, quote=quote, invoice=invoice)


@po_invoice_bp.route('/invoices')
@login_required
def index_invoice():
    user_role = session.get('role')
    db = get_db()
    
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        vendor = get_vendor_by_id(vendor_id)
        v_name = vendor['company_name'] if vendor else ""
        pos = db.purchase_orders.find({'vendor': v_name})
        po_ids = [po['_id'] for po in pos]
        invoices = get_all_invoices({'purchase_order_id': {'$in': po_ids}})
    else:
        invoices = get_all_invoices()
        
    # Resolve PO numbers for UI
    for inv in invoices:
        po = get_po_by_id(inv['purchase_order_id'])
        inv['po_number'] = po['po_number'] if po else "Unknown"
        inv['vendor'] = po['vendor'] if po else "Unknown"
        
    return render_template('po_invoice/index_invoice.html', invoices=invoices)

@po_invoice_bp.route('/invoices/generate', methods=['GET', 'POST'])
@login_required
@role_required('Procurement Officer', 'Vendor')
def generate_invoice():
    user_role = session.get('role')
    user_email = session.get('email')
    
    db = get_db()
    
    # Get POs that don't have invoices yet
    if user_role == 'Vendor':
        vendor_id = session.get('vendor_id')
        vendor = get_vendor_by_id(vendor_id)
        v_name = vendor['company_name'] if vendor else ""
        po_query = {'vendor': v_name, 'status': 'Sent'}
    else:
        po_query = {'status': 'Sent'}
        
    eligible_pos = list(db.purchase_orders.find(po_query))
    
    # Filter POs that already have invoices
    pos_without_invoices = []
    for po in eligible_pos:
        if not get_invoice_by_po(po['_id']):
            pos_without_invoices.append(po)
            
    # Allow pre-selecting PO from URL
    pre_selected_po_id = request.args.get('po_id', '')
    pre_selected_po = None
    if pre_selected_po_id:
        pre_selected_po = get_po_by_id(pre_selected_po_id)
        
    if request.method == 'POST':
        po_id = request.form.get('purchase_order_id', '').strip()
        subtotal = request.form.get('subtotal', '0')
        
        if not po_id or not subtotal:
            flash("Please choose a valid PO.", "danger")
        else:
            invoice = create_invoice(po_id, subtotal)
            if invoice:
                log_activity(f"Generated invoice {invoice['invoice_number']} for PO", user_email)
                flash(f"Invoice {invoice['invoice_number']} generated successfully!", "success")
                return redirect(url_for('po_invoice.detail_invoice', invoice_id=str(invoice['_id'])))
            else:
                flash("Error generating Invoice.", "danger")
                
    return render_template(
        'po_invoice/generate_invoice.html',
        pos=pos_without_invoices,
        pre_selected_po=pre_selected_po
    )

@po_invoice_bp.route('/invoices/<invoice_id>')
@login_required
def detail_invoice(invoice_id):
    invoice = get_invoice_by_id(invoice_id)
    if not invoice:
        flash("Invoice not found.", "danger")
        return redirect(url_for('po_invoice.index_invoice'))
        
    po = get_po_by_id(invoice['purchase_order_id'])
    quote = get_quotation_by_id(po['quotation_id']) if po else None
    rfq = get_rfq_by_id(quote['rfq_id']) if quote else None
    
    return render_template('po_invoice/detail_invoice.html', invoice=invoice, po=po, rfq=rfq)

@po_invoice_bp.route('/invoices/pay/<invoice_id>', methods=['POST'])
@login_required
@role_required('Manager', 'Procurement Officer')
def pay_invoice(invoice_id):
    user_email = session.get('email')
    invoice = get_invoice_by_id(invoice_id)
    if invoice:
        success = update_invoice_status(invoice_id, 'Paid')
        if success:
            log_activity(f"Marked Invoice {invoice['invoice_number']} as Paid", user_email)
            flash(f"Invoice {invoice['invoice_number']} successfully paid/closed.", "success")
        else:
            flash("Error updating invoice.", "danger")
    else:
        flash("Invoice not found.", "danger")
    return redirect(url_for('po_invoice.detail_invoice', invoice_id=invoice_id))
