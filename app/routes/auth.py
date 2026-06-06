from flask import Blueprint, render_template, redirect, url_for, request, session, flash
from functools import wraps
from app.models.user import create_user, get_user_by_email, verify_user_password
from app.models.vendor import create_vendor, get_all_vendors
from app.models.activity import log_activity

auth_bp = Blueprint('auth', __name__)

# Authentication Decorators
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'email' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'email' not in session:
                flash("Please log in to access this page.", "warning")
                return redirect(url_for('auth.login'))
            user_role = session.get('role')
            if user_role not in roles:
                flash(f"Unauthorized. This action requires one of the following roles: {', '.join(roles)}", "danger")
                return redirect(url_for('dashboard.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if 'email' in session:
        return redirect(url_for('dashboard.index'))
        
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash("All fields are required.", "danger")
            return render_template('auth/login.html')
            
        user = get_user_by_email(email)
        if user and verify_user_password(email, password):
            session['email'] = user['email']
            session['name'] = user['name']
            session['role'] = user['role']
            session['user_id'] = str(user['_id'])
            if 'vendor_id' in user:
                session['vendor_id'] = str(user['vendor_id'])
            
            log_activity("User logged in", email)
            flash(f"Welcome back, {user['name']}!", "success")
            return redirect(url_for('dashboard.index'))
        else:
            flash("Invalid email or password.", "danger")
            
    return render_template('auth/login.html')

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if 'email' in session:
        return redirect(url_for('dashboard.index'))
        
    vendors_list = get_all_vendors()
    
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        role = request.form.get('role', '').strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        country = request.form.get('country', '').strip()
        additional_info = request.form.get('additional_info', '').strip()
        
        # Vendor-specific inputs
        vendor_mode = request.form.get('vendor_mode', 'existing')
        existing_vendor_id = request.form.get('existing_vendor_id', '')
        new_company_name = request.form.get('new_company_name', '').strip()
        new_gst_number = request.form.get('new_gst_number', '').strip()
        new_category = request.form.get('new_category', '').strip()
        
        if not first_name or not last_name or not email or not password or not role:
            flash("Required fields are missing.", "danger")
            return render_template('auth/signup.html', vendors=vendors_list)
            
        if get_user_by_email(email):
            flash("A user with this email already exists.", "danger")
            return render_template('auth/signup.html', vendors=vendors_list)
            
        name = f"{first_name} {last_name}"
        vendor_id = None
        
        if role == 'Vendor':
            if vendor_mode == 'existing' and existing_vendor_id:
                vendor_id = existing_vendor_id
            elif vendor_mode == 'new':
                if not new_company_name or not new_gst_number or not new_category:
                    flash("Please provide all company details for registration.", "danger")
                    return render_template('auth/signup.html', vendors=vendors_list)
                vendor = create_vendor(new_company_name, new_gst_number, new_category, phone or email)
                if vendor:
                    vendor_id = vendor['_id']
                    log_activity(f"Registered new vendor profile: {new_company_name}", email)
                else:
                    flash("Error creating vendor profile.", "danger")
                    return render_template('auth/signup.html', vendors=vendors_list)
        
        user = create_user(
            name=name,
            email=email,
            password=password,
            role=role,
            phone=phone,
            address=address,
            country=country,
            additional_info=additional_info,
            vendor_id=vendor_id
        )
        
        if user:
            log_activity(f"Registered user with role {role}", email)
            flash("Registration successful! Please log in.", "success")
            return redirect(url_for('auth.login'))
        else:
            flash("An error occurred during registration.", "danger")
            
    return render_template('auth/signup.html', vendors=vendors_list)

@auth_bp.route('/logout')
def logout():
    email = session.get('email')
    if email:
        log_activity("User logged out", email)
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for('auth.login'))
