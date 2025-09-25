"""
Cart blueprint.
"""
from flask import Blueprint

bp = Blueprint('cart', __name__)

from app.blueprints.cart import routes