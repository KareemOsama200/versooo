"""
Shopping cart routes.
"""
from flask import render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import current_user, login_required
from app.blueprints.cart import bp
from app.models.cart import Cart, CartItem
from app.models.product import ProductVariant
from app import db

def get_cart():
    """Get or create cart for current user or session."""
    if current_user.is_authenticated:
        return Cart.get_or_create(user=current_user)
    else:
        # For guest users, use session
        session_key = session.get('cart_session_key')
        if not session_key:
            import uuid
            session_key = str(uuid.uuid4())
            session['cart_session_key'] = session_key
        
        return Cart.get_or_create(session_key=session_key)

@bp.route('/')
def index():
    """Shopping cart page."""
    cart = get_cart()
    return render_template('cart/index.html', cart=cart)

@bp.route('/add', methods=['POST'])
def add_item():
    """Add item to cart."""
    variant_id = request.form.get('variant_id', type=int)
    quantity = request.form.get('quantity', 1, type=int)
    
    if not variant_id or quantity <= 0:
        flash('Invalid product selection.', 'error')
        return redirect(request.referrer or url_for('main.shop'))
    
    variant = ProductVariant.query.get_or_404(variant_id)
    
    # Check if product is active
    if not variant.product.status.value == 'active':
        flash('This product is no longer available.', 'error')
        return redirect(request.referrer or url_for('main.shop'))
    
    # Check inventory
    if variant.product.track_inventory and variant.inventory_quantity < quantity:
        flash(f'Only {variant.inventory_quantity} items available in stock.', 'error')
        return redirect(request.referrer or url_for('main.shop'))
    
    # Get or create cart
    cart = get_cart()
    
    # Add item to cart
    try:
        cart.add_item(variant, quantity)
        flash(f'Added {quantity} x {variant.product.name} to cart.', 'success')
    except Exception as e:
        flash('Error adding item to cart. Please try again.', 'error')
        db.session.rollback()
    
    # Return JSON response for AJAX requests
    if request.headers.get('Content-Type') == 'application/json' or request.is_json:
        return jsonify({
            'success': True,
            'message': f'Added to cart',
            'cart_count': cart.get_total_quantity()
        })
    
    return redirect(request.referrer or url_for('cart.index'))

@bp.route('/update', methods=['POST'])
def update_item():
    """Update cart item quantity."""
    variant_id = request.form.get('variant_id', type=int)
    quantity = request.form.get('quantity', 0, type=int)
    
    if not variant_id:
        flash('Invalid item.', 'error')
        return redirect(url_for('cart.index'))
    
    cart = get_cart()
    
    try:
        if quantity > 0:
            # Check inventory
            variant = ProductVariant.query.get_or_404(variant_id)
            if variant.product.track_inventory and variant.inventory_quantity < quantity:
                flash(f'Only {variant.inventory_quantity} items available in stock.', 'error')
                return redirect(url_for('cart.index'))
            
            cart.update_item_quantity(variant_id, quantity)
            flash('Cart updated.', 'success')
        else:
            cart.remove_item(variant_id)
            flash('Item removed from cart.', 'success')
    except Exception as e:
        flash('Error updating cart. Please try again.', 'error')
        db.session.rollback()
    
    return redirect(url_for('cart.index'))

@bp.route('/remove', methods=['POST'])
def remove_item():
    """Remove item from cart."""
    variant_id = request.form.get('variant_id', type=int)
    
    if not variant_id:
        flash('Invalid item.', 'error')
        return redirect(url_for('cart.index'))
    
    cart = get_cart()
    
    try:
        if cart.remove_item(variant_id):
            flash('Item removed from cart.', 'success')
        else:
            flash('Item not found in cart.', 'error')
    except Exception as e:
        flash('Error removing item from cart. Please try again.', 'error')
        db.session.rollback()
    
    return redirect(url_for('cart.index'))

@bp.route('/clear', methods=['POST'])
def clear_cart():
    """Clear all items from cart."""
    cart = get_cart()
    
    try:
        cart.clear()
        flash('Cart cleared.', 'success')
    except Exception as e:
        flash('Error clearing cart. Please try again.', 'error')
        db.session.rollback()
    
    return redirect(url_for('cart.index'))

# AJAX endpoints
@bp.route('/api/count')
def get_cart_count():
    """Get cart item count for AJAX."""
    cart = get_cart()
    return jsonify({'count': cart.get_total_quantity()})

@bp.route('/api/mini-cart')
def mini_cart():
    """Get mini cart data for dropdown."""
    cart = get_cart()
    
    items = []
    for item in cart.items.limit(5):  # Show only first 5 items
        items.append({
            'id': item.id,
            'product_name': item.product.name,
            'variant_display': item.product_variant.display_name,
            'quantity': item.quantity,
            'unit_price': float(item.unit_price),
            'total_price': float(item.get_total_price()),
            'product_image': item.product.get_main_image(),
            'product_url': url_for('main.product_detail', slug=item.product.slug)
        })
    
    return jsonify({
        'items': items,
        'total_quantity': cart.get_total_quantity(),
        'subtotal': float(cart.get_subtotal()),
        'has_more': cart.get_total_items_count() > 5
    })

@bp.route('/api/add', methods=['POST'])
def api_add_item():
    """Add item to cart via AJAX."""
    data = request.get_json()
    
    if not data:
        return jsonify({'success': False, 'message': 'Invalid data'}), 400
    
    variant_id = data.get('variant_id')
    quantity = data.get('quantity', 1)
    
    if not variant_id or quantity <= 0:
        return jsonify({'success': False, 'message': 'Invalid product selection'}), 400
    
    variant = ProductVariant.query.get(variant_id)
    if not variant:
        return jsonify({'success': False, 'message': 'Product not found'}), 404
    
    # Check if product is active
    if not variant.product.status.value == 'active':
        return jsonify({'success': False, 'message': 'Product not available'}), 400
    
    # Check inventory
    if variant.product.track_inventory and variant.inventory_quantity < quantity:
        return jsonify({
            'success': False, 
            'message': f'Only {variant.inventory_quantity} items available'
        }), 400
    
    # Get or create cart
    cart = get_cart()
    
    try:
        cart.add_item(variant, quantity)
        
        return jsonify({
            'success': True,
            'message': 'Added to cart',
            'cart_count': cart.get_total_quantity(),
            'cart_subtotal': float(cart.get_subtotal())
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': 'Error adding to cart'}), 500