"""
Main application entry point for Verso e-commerce store.
"""
from app import create_app, db
from app.models.user import User
from app.models.product import Product, ProductVariant, ProductMedia
from app.models.cart import Cart, CartItem
from app.models.order import Order, OrderItem
from app.models.settings import SiteSettings
from app.models.contact import ContactMessage
from app.models.audit import StaffActionLog

app = create_app()

@app.shell_context_processor
def make_shell_context():
    """Make database models available in shell context."""
    return {
        'db': db,
        'User': User,
        'Product': Product,
        'ProductVariant': ProductVariant,
        'ProductMedia': ProductMedia,
        'Cart': Cart,
        'CartItem': CartItem,
        'Order': Order,
        'OrderItem': OrderItem,
        'SiteSettings': SiteSettings,
        'ContactMessage': ContactMessage,
        'StaffActionLog': StaffActionLog
    }

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)