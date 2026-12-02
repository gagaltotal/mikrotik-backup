"""HTTP error handlers."""
from flask import jsonify, render_template, request


def register_error_handlers(app) -> None:
    @app.errorhandler(404)
    def _e404(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Not found'}), 404
        return render_template('error.html', code=404, msg='Page not found'), 404

    @app.errorhandler(403)
    def _e403(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Forbidden'}), 403
        return render_template('error.html', code=403, msg='Access denied'), 403

    @app.errorhandler(500)
    def _e500(e):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Internal error'}), 500
        return render_template('error.html', code=500, msg='Internal server error'), 500