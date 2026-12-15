"""Analytics blueprint serving study statistics pages and Chart.js JSON endpoints."""

from flask import Blueprint, render_template, jsonify, session
from database.db import get_analytics_stats
from utils.helpers import login_required, calculate_user_storage

analytics_bp = Blueprint('analytics', __name__)


@analytics_bp.route('/analytics')
@login_required
def analytics_page():
    """Render the study analytics dashboard with subject, topic, and timeline charts."""
    user_id = session['user_id']
    stats = get_analytics_stats(user_id)
    storage_used = calculate_user_storage(user_id)

    return render_template(
        'analytics.html',
        stats=stats,
        storage_used=storage_used
    )


@analytics_bp.route('/api/analytics')
@login_required
def analytics_api():
    """Return live analytics JSON data for Chart.js rendering."""
    user_id = session['user_id']
    stats = get_analytics_stats(user_id)
    return jsonify({
        'success': True,
        'data': stats
    })
