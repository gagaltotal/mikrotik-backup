"""Router controller."""
from flask import (flash, jsonify, redirect, render_template, request,
                   url_for)

from decorators import csrf_protect, login_required
from models import Router
from services import RouterService


class RouterController:
    """CRUD pages and connectivity APIs for routers."""

    @staticmethod
    @login_required
    def index():
        rows = Router.query.order_by(Router.name).all()
        return render_template('routers.html', routers=rows)

    @staticmethod
    @login_required
    @csrf_protect
    def new():
        if request.method == 'POST':
            errors = RouterService.validate_form(request.form)
            if errors:
                for e in errors:
                    flash(e, 'error')
                return render_template('router_form.html',
                                       router=request.form, is_edit=False)
            RouterService.insert(request.form)
            flash(f'Router "{request.form["name"]}" added.', 'success')
            return redirect(url_for('routers'))
        return render_template('router_form.html', router=None, is_edit=False)

    @staticmethod
    @login_required
    @csrf_protect
    def edit(rid):
        row = Router.query.get(rid)
        if not row:
            if (request.headers.get('X-Requested-With') == 'XMLHttpRequest'
                    or request.is_json):
                return jsonify({'success': False,
                                'message': 'Data router tidak ditemukan.'}), 404
            flash('Data router tidak ditemukan.', 'error')
            return redirect(url_for('routers'))

        if request.method == 'POST':
            errors = RouterService.validate_form(request.form, is_edit=True)
            if errors:
                for e in errors:
                    flash(e, 'error')
                return render_template('router_form.html', router=request.form,
                                       is_edit=True, rid=rid)

            RouterService.update(row, request.form)
            flash(f'Router "{request.form["name"]}" berhasil diperbarui.', 'success')
            return redirect(url_for('routers'))

        return render_template('router_form.html', router=row, is_edit=True, rid=rid)

    @staticmethod
    @login_required
    @csrf_protect
    def delete(rid):
        row_data = Router.query.get(rid)
        if not row_data:
            if (request.headers.get('X-Requested-With') == 'XMLHttpRequest'
                    or request.is_json):
                return jsonify({'success': False,
                                'message': 'Data router tidak ditemukan atau sudah dihapus.'}), 404
            flash('Data router tidak ditemukan atau sudah dihapus.', 'error')
            return redirect(url_for('routers'))

        name = RouterService.delete(row_data)

        if (request.headers.get('X-Requested-With') == 'XMLHttpRequest'
                or request.is_json):
            return jsonify({'success': True,
                            'message': f'Router "{name}" berhasil dihapus.'})

        flash(f'Router "{name}" berhasil dihapus.', 'success')
        return redirect(url_for('routers'))

    @staticmethod
    @login_required
    @csrf_protect
    def api_test_inline():
        data = request.get_json(silent=True) or request.form
        return jsonify(RouterService.test_inline(data))

    @staticmethod
    @login_required
    @csrf_protect
    def api_test_saved(rid):
        row = Router.query.get_or_404(rid)
        return jsonify(RouterService.test_saved(row))