"""Math captcha service (server-side generated and verified).

The answer is never sent to the browser: only the question (e.g. ``7 × 8``)
is rendered. The session stores an HMAC digest of the correct answer, so the
challenge cannot be read or replayed from the client side.
"""
import hashlib
import hmac
import secrets
import time

from flask import current_app, session

_SESSION_KEY = '_captcha'
_TTL_SECONDS = 600  # a challenge stays valid for 10 minutes

class CaptchaService:
    """Arithmetic captcha using addition, subtraction and multiplication."""

    OPERATORS = ('add', 'sub', 'mul')

    # ── helpers ─────────────────────────────────────────────────
    @staticmethod
    def _randint(low: int, high: int) -> int:
        return secrets.randbelow(high - low + 1) + low

    @staticmethod
    def _digest(nonce: str, answer) -> str:
        key = current_app.secret_key
        if isinstance(key, str):
            key = key.encode('utf-8')
        message = f'{nonce}:{answer}'.encode('utf-8')
        return hmac.new(key, message, hashlib.sha256).hexdigest()

    # ── public API ──────────────────────────────────────────────
    @classmethod
    def generate(cls) -> str:
        """Create a new challenge and return its question text."""
        kind = secrets.choice(cls.OPERATORS)

        if kind == 'add':
            a, b = cls._randint(1, 20), cls._randint(1, 20)
            symbol, answer = '+', a + b
        elif kind == 'sub':
            a = cls._randint(5, 20)
            b = cls._randint(1, a)          # never produce a negative result
            symbol, answer = '-', a - b
        else:
            a, b = cls._randint(2, 9), cls._randint(2, 9)
            symbol, answer = '×', a * b

        nonce = secrets.token_hex(16)
        session[_SESSION_KEY] = {
            'digest': cls._digest(nonce, answer),
            'nonce': nonce,
            'issued_at': time.time(),
        }
        return f'{a} {symbol} {b}'

    @classmethod
    def verify(cls, user_answer) -> bool:
        """Validate the submitted answer once, then invalidate the challenge."""
        data = session.pop(_SESSION_KEY, None)
        if not data:
            return False

        try:
            issued_at = float(data.get('issued_at', 0))
        except (TypeError, ValueError):
            return False

        if time.time() - issued_at > _TTL_SECONDS:
            return False

        if user_answer is None:
            return False

        try:
            normalized = str(int(str(user_answer).strip()))
        except (TypeError, ValueError):
            return False

        expected = data.get('digest') or ''
        actual = cls._digest(data.get('nonce') or '', normalized)
        return hmac.compare_digest(expected, actual)