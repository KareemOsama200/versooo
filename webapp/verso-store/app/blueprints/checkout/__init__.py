"""
Checkout blueprint.
"""
from flask import Blueprint

bp = Blueprint('checkout', __name__)

from app.blueprints.checkout import routes