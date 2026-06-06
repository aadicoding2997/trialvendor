from flask import Blueprint, render_template, request, session
from app.routes.auth import login_required, role_required
from app.models.activity import get_all_logs

activity_bp = Blueprint('activity', __name__)

@activity_bp.route('/activity')
@login_required
@role_required('Admin', 'Procurement Officer', 'Manager')
def index():
    search = request.args.get('search', '').strip()
    user_filter = request.args.get('user_filter', '').strip()
    
    query = {}
    if search:
        query['action'] = {'$regex': search, '$options': 'i'}
    if user_filter:
        query['user'] = {'$regex': user_filter, '$options': 'i'}
        
    logs = get_all_logs(query)
    
    return render_template(
        'activity/index.html',
        logs=logs,
        search=search,
        user_filter=user_filter
    )
