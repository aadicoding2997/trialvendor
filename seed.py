import sys
from datetime import datetime, timedelta
from pymongo import MongoClient
from werkzeug.security import generate_password_hash

def seed_db(db=None):
    if db is None:
        print("Connecting to MongoDB...")
        client = MongoClient('mongodb://localhost:27017/')
        db = client['vendorbridge']

    # Drop existing collections to start fresh
    print("Dropping existing collections...")
    db.users.drop()
    db.vendors.drop()
    db.rfqs.drop()
    db.quotations.drop()
    db.approvals.drop()
    db.purchase_orders.drop()
    db.invoices.drop()
    db.activity_logs.drop()

    print("Seeding vendors...")
    acme_id = db.vendors.insert_one({
        'company_name': 'Acme Stationery Corp',
        'gst_number': '27AAAAA1111A1Z1',
        'category': 'Stationery',
        'contact': '+91 98765 43210',
        'rating': 4.5,
        'status': 'Active'
    }).inserted_id

    tech_id = db.vendors.insert_one({
        'company_name': 'TechSolutions Hardware Ltd',
        'gst_number': '27BBBBB2222B1Z2',
        'category': 'IT Hardware',
        'contact': '+91 98765 43211',
        'rating': 4.8,
        'status': 'Active'
    }).inserted_id

    office_depot_id = db.vendors.insert_one({
        'company_name': 'Office Comfort Furniture',
        'gst_number': '27CCCCC3333C1Z3',
        'category': 'Furniture',
        'contact': '+91 98765 43212',
        'rating': 4.2,
        'status': 'Active'
    }).inserted_id

    global_logistics_id = db.vendors.insert_one({
        'company_name': 'Global Shipping Services',
        'gst_number': '27DDDDD4444D1Z4',
        'category': 'Logistics',
        'contact': '+91 98765 43213',
        'rating': 3.5,
        'status': 'Inactive'
    }).inserted_id

    print("Seeding users...")
    admin_pw = generate_password_hash("admin123")
    officer_pw = generate_password_hash("officer123")
    manager_pw = generate_password_hash("manager123")
    vendor_pw = generate_password_hash("vendor123")

    db.users.insert_one({
        'name': 'System Administrator',
        'email': 'admin@vendorbridge.com',
        'password_hash': admin_pw,
        'role': 'Admin',
        'phone': '+91 99999 88888',
        'address': 'Corporate HQ, Sector 62',
        'country': 'India',
        'additional_info': 'Super admin user.'
    })

    officer_id = db.users.insert_one({
        'name': 'Priya Sharma',
        'email': 'officer@vendorbridge.com',
        'password_hash': officer_pw,
        'role': 'Procurement Officer',
        'phone': '+91 99999 77777',
        'address': 'Procurement Dept, Block B',
        'country': 'India',
        'additional_info': 'Senior procurement lead.'
    }).inserted_id

    manager_id = db.users.insert_one({
        'name': 'Rajesh Gupta',
        'email': 'manager@vendorbridge.com',
        'password_hash': manager_pw,
        'role': 'Manager',
        'phone': '+91 99999 66666',
        'address': 'Finance Office, Block A',
        'country': 'India',
        'additional_info': 'Approver for expenses > $1,000.'
    }).inserted_id

    # Create user accounts for vendors
    db.users.insert_one({
        'name': 'John Doe (Acme Vendor)',
        'email': 'vendor@vendorbridge.com',
        'password_hash': vendor_pw,
        'role': 'Vendor',
        'phone': '+91 98765 43210',
        'address': 'Industrial Area, Phase II',
        'country': 'India',
        'additional_info': 'Acme Stationery Corp Primary Rep',
        'vendor_id': acme_id
    })

    db.users.insert_one({
        'name': 'Sarah Jenkins (TechSolutions Rep)',
        'email': 'tech@vendorbridge.com',
        'password_hash': vendor_pw,
        'role': 'Vendor',
        'phone': '+91 98765 43211',
        'address': 'Tech Park, Building C',
        'country': 'India',
        'additional_info': 'TechSolutions Rep',
        'vendor_id': tech_id
    })

    print("Seeding RFQs...")
    # RFQ 1: Open
    rfq1_id = db.rfqs.insert_one({
        'title': 'Office Laptops Procurement',
        'description': 'Request for Quotation for 25 high-performance laptops (Intel i7, 16GB RAM, 512GB SSD) for the software engineering team.',
        'quantity': 25,
        'deadline': (datetime.utcnow() + timedelta(days=14)).strftime('%Y-%m-%d'),
        'assigned_vendors': [tech_id, office_depot_id],
        'status': 'Open',
        'created_by': 'officer@vendorbridge.com',
        'created_at': datetime.utcnow() - timedelta(days=3)
    }).inserted_id

    # RFQ 2: Under Review (with quotes)
    rfq2_id = db.rfqs.insert_one({
        'title': 'Ergonomic Desk Chairs',
        'description': 'Procurement of 50 ergonomic mesh-back office chairs with adjustable armrests and lumbar support.',
        'quantity': 50,
        'deadline': (datetime.utcnow() + timedelta(days=5)).strftime('%Y-%m-%d'),
        'assigned_vendors': [office_depot_id, acme_id],
        'status': 'Under Review',
        'created_by': 'officer@vendorbridge.com',
        'created_at': datetime.utcnow() - timedelta(days=5)
    }).inserted_id

    # RFQ 3: PO Generated (Archived/Completed)
    rfq3_id = db.rfqs.insert_one({
        'title': 'Quarterly Stationery Supply',
        'description': 'Supply of folders, pens, notebook refills, whiteboard markers, and post-it notes for all office blocks.',
        'quantity': 1,
        'deadline': (datetime.utcnow() - timedelta(days=10)).strftime('%Y-%m-%d'),
        'assigned_vendors': [acme_id],
        'status': 'PO Generated',
        'created_by': 'officer@vendorbridge.com',
        'created_at': datetime.utcnow() - timedelta(days=15)
    }).inserted_id

    print("Seeding Quotations...")
    # Quotations for RFQ 2 (Ergonomic Chairs) - Under Review
    q_chairs_office = db.quotations.insert_one({
        'rfq_id': rfq2_id,
        'vendor_id': office_depot_id,
        'price': 210000.0, # 4200 per chair
        'delivery_days': 10,
        'notes': 'High-quality ergonomic chairs with 3-year warranty included. Free assembly.',
        'status': 'Submitted',
        'submitted_at': datetime.utcnow() - timedelta(days=2)
    }).inserted_id

    q_chairs_acme = db.quotations.insert_one({
        'rfq_id': rfq2_id,
        'vendor_id': acme_id,
        'price': 225000.0, # 4500 per chair
        'delivery_days': 7,
        'notes': 'Acme premier ergonomic models. Faster delivery. 2-year warranty.',
        'status': 'Submitted',
        'submitted_at': datetime.utcnow() - timedelta(days=1)
    }).inserted_id

    # Quotations for RFQ 3 (Stationery Supply) - Approved
    q_stationery_acme = db.quotations.insert_one({
        'rfq_id': rfq3_id,
        'vendor_id': acme_id,
        'price': 15000.0,
        'delivery_days': 3,
        'notes': 'Standard bulk discount package. All items available in stock.',
        'status': 'Approved',
        'submitted_at': datetime.utcnow() - timedelta(days=12)
    }).inserted_id

    print("Seeding Approvals...")
    # Approval for stationery
    db.approvals.insert_one({
        'quotation_id': q_stationery_acme,
        'manager_id': manager_id,
        'status': 'Approved',
        'remarks': 'Pricing is within normal limits. Fast delivery requested. Approved.',
        'timestamp': datetime.utcnow() - timedelta(days=11)
    })

    print("Seeding POs...")
    po_id = db.purchase_orders.insert_one({
        'po_number': 'PO-2026-0001',
        'quotation_id': q_stationery_acme,
        'vendor': 'Acme Stationery Corp',
        'amount': 15000.0,
        'status': 'Invoiced',
        'created_at': datetime.utcnow() - timedelta(days=10)
    }).inserted_id

    print("Seeding Invoices...")
    subtotal = 15000.0
    gst = round(subtotal * 0.18, 2)
    total = round(subtotal + gst, 2)

    db.invoices.insert_one({
        'invoice_number': 'INV-2026-0001',
        'purchase_order_id': po_id,
        'subtotal': subtotal,
        'gst': gst,
        'total': total,
        'status': 'Paid',
        'created_at': datetime.utcnow() - timedelta(days=8)
    })

    print("Seeding Activity Logs...")
    db.activity_logs.insert_many([
        {
            'action': 'User logged in',
            'user': 'admin@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=15)
        },
        {
            'action': 'Added new vendor: Acme Stationery Corp',
            'user': 'admin@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=15)
        },
        {
            'action': 'Created RFQ: Quarterly Stationery Supply',
            'user': 'officer@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=15)
        },
        {
            'action': 'Submitted quotation for RFQ: Quarterly Stationery Supply (Rs. 15,000)',
            'user': 'vendor@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=12)
        },
        {
            'action': 'Sent Quotation for Approval: Acme Stationery Corp (RFQ: Quarterly Stationery Supply)',
            'user': 'officer@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=11)
        },
        {
            'action': 'Approved Quotation (RFQ: Quarterly Stationery Supply)',
            'user': 'manager@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=11)
        },
        {
            'action': 'Generated Purchase Order PO-2026-0001',
            'user': 'officer@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=10)
        },
        {
            'action': 'Generated Invoice INV-2026-0001 for PO-2026-0001',
            'user': 'officer@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=8)
        },
        {
            'action': 'Created RFQ: Office Laptops Procurement',
            'user': 'officer@vendorbridge.com',
            'timestamp': datetime.utcnow() - timedelta(days=3)
        }
    ])

    print("Database seeding completed successfully!")

if __name__ == '__main__':
    seed_db()
