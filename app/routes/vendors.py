from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from app.routes.auth import login_required, role_required
from app.models.vendor import create_vendor, get_all_vendors, get_vendor_by_id, update_vendor, delete_vendor
from app.models.activity import log_activity

vendors_bp = Blueprint('vendors', __name__)

@vendors_bp.route('/vendors', methods=['GET', 'POST'])
@login_required
@role_required('Admin', 'Procurement Officer', 'Manager')
def index():
    user_role = session.get('role')
    user_email = session.get('email')
    
    # Handle New Vendor Submission (Admin and Procurement Officer only)
    if request.method == 'POST':
        if user_role not in ['Admin', 'Procurement Officer']:
            flash("Unauthorized action.", "danger")
            return redirect(url_for('vendors.index'))
            
        company_name = request.form.get('company_name', '').strip()
        gst_number = request.form.get('gst_number', '').strip()
        category = request.form.get('category', '').strip()
        contact = request.form.get('contact', '').strip()
        rating = request.form.get('rating', '0')
        status = request.form.get('status', 'Active')
        
        if not company_name or not gst_number or not category or not contact:
            flash("Please fill in all required fields.", "danger")
        else:
            vendor = create_vendor(company_name, gst_number, category, contact, rating, status)
            if vendor:
                log_activity(f"Added vendor: {company_name}", user_email)
                flash(f"Vendor '{company_name}' added successfully!", "success")
            else:
                flash("Error adding vendor.", "danger")
        return redirect(url_for('vendors.index'))

    # Filters and Search
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', 'All').strip()
    
    query = {}
    if search:
        query['$or'] = [
            {'company_name': {'$regex': search, '$options': 'i'}},
            {'category': {'$regex': search, '$options': 'i'}}
        ]
    if status_filter != 'All':
        query['status'] = status_filter
        
    vendors_list = get_all_vendors(query)
    
    # Check if UI needs to open the 'Add Vendor' modal automatically
    show_add_modal = request.args.get('add', '') == 'true'
    
    return render_template(
        'vendors/index.html',
        vendors=vendors_list,
        search=search,
        status_filter=status_filter,
        show_add_modal=show_add_modal
    )

@vendors_bp.route('/vendors/edit/<vendor_id>', methods=['POST'])
@login_required
@role_required('Admin', 'Procurement Officer')
def edit(vendor_id):
    user_email = session.get('email')
    
    company_name = request.form.get('company_name', '').strip()
    gst_number = request.form.get('gst_number', '').strip()
    category = request.form.get('category', '').strip()
    contact = request.form.get('contact', '').strip()
    rating = request.form.get('rating', '0')
    status = request.form.get('status', 'Active')
    
    if not company_name or not gst_number or not category or not contact:
        flash("All fields are required for updates.", "danger")
    else:
        update_data = {
            'company_name': company_name,
            'gst_number': gst_number,
            'category': category,
            'contact': contact,
            'rating': rating,
            'status': status
        }
        success = update_vendor(vendor_id, update_data)
        if success:
            log_activity(f"Updated vendor profile: {company_name}", user_email)
            flash("Vendor profile updated successfully.", "success")
        else:
            flash("Error updating vendor.", "danger")
            
    return redirect(url_for('vendors.index'))

@vendors_bp.route('/vendors/delete/<vendor_id>', methods=['POST'])
@login_required
@role_required('Admin', 'Procurement Officer')
def delete(vendor_id):
    user_email = session.get('email')
    vendor = get_vendor_by_id(vendor_id)
    if vendor:
        success = delete_vendor(vendor_id)
        if success:
            log_activity(f"Deleted vendor profile: {vendor['company_name']}", user_email)
            flash(f"Vendor '{vendor['company_name']}' deleted successfully.", "success")
        else:
            flash("Error deleting vendor.", "danger")
    else:
        flash("Vendor not found.", "danger")
    return redirect(url_for('vendors.index'))
