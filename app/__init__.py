from flask import Flask, session, g
from config import Config
from app.db import init_db

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize Database
    init_db(app)

    # Context processor to inject user information to all templates
    @app.context_processor
    def inject_user():
        from app.models.user import get_user_by_email
        user = None
        if 'email' in session:
            user = get_user_by_email(session['email'])
        return dict(current_user=user)

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.vendors import vendors_bp
    from app.routes.rfq import rfq_bp
    from app.routes.quotations import quotations_bp
    from app.routes.approvals import approvals_bp
    from app.routes.po_invoice import po_invoice_bp
    from app.routes.reports import reports_bp
    from app.routes.activity import activity_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(vendors_bp)
    app.register_blueprint(rfq_bp)
    app.register_blueprint(quotations_bp)
    app.register_blueprint(approvals_bp)
    app.register_blueprint(po_invoice_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(activity_bp)

    return app
