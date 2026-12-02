"""Real-time / health controller."""
from flask import Response, jsonify, stream_with_context

from decorators import login_required
from models import Router
from services import status_hub


class EventController:
    """SSE stream, router status snapshot and health probe."""

    @staticmethod
    @login_required
    def sse_events():
        return Response(
            stream_with_context(status_hub.stream()),
            mimetype='text/event-stream',
            headers={'Cache-Control': 'no-cache',
                     'X-Accel-Buffering': 'no',
                     'Connection': 'keep-alive'},
        )

    @staticmethod
    @login_required
    def routers_status():
        routers = Router.query.order_by(Router.name).all()
        return jsonify({'routers': [
            {'id': r.id, 'name': r.name, 'last_status': r.last_status,
             'last_seen': r.last_seen.isoformat() if r.last_seen else None}
            for r in routers
        ]})

    @staticmethod
    def health():
        return jsonify({'status': 'ok'})