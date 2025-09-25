"""
API routes for AJAX endpoints.
"""
from flask import request, jsonify, current_app
from flask_login import current_user
from sqlalchemy import or_, and_
from app.blueprints.api import bp
from app.models.product import Product, ProductVariant, ProductStatus
from app.models.cart import Cart
from app.models.user import User
from app import db

@bp.route('/products')
def products():
    """Get products with filtering for search/autocomplete."""
    query = request.args.get('q', '').strip()
    category = request.args.get('category')
    limit = request.args.get('limit', 10, type=int)
    
    # Base query
    products_query = Product.query.filter(Product.status == ProductStatus.ACTIVE)
    
    # Search filter
    if query:
        products_query = products_query.filter(
            or_(
                Product.name.ilike(f'%{query}%'),
                Product.description.ilike(f'%{query}%')
            )
        )
    
    # Category filter
    if category:
        products_query = products_query.join(Product.categories).filter(
            Product.categories.any(slug=category)
        )
    
    # Limit results
    products = products_query.limit(limit).all()
    
    # Format response
    results = []
    for product in products:
        results.append({
            'id': product.id,
            'name': product.name,
            'slug': product.slug,
            'price': float(product.price),
            'compare_at_price': float(product.compare_at_price) if product.compare_at_price else None,
            'image': product.get_main_image(),
            'is_new': product.is_new,
            'has_discount': product.has_discount,
            'discount_percentage': product.discount_percentage,
            'url': f"/product/{product.slug}/"
        })
    
    return jsonify({
        'products': results,
        'count': len(results)
    })

@bp.route('/products/<int:product_id>/variants')
def product_variants(product_id):
    """Get product variants."""
    product = Product.query.get_or_404(product_id)
    
    variants = []
    for variant in product.variants:
        variants.append({
            'id': variant.id,
            'size': variant.size,
            'color': variant.color,
            'price': float(variant.effective_price),
            'inventory': variant.inventory_quantity,
            'in_stock': variant.is_in_stock,
            'display_name': variant.display_name
        })
    
    return jsonify({'variants': variants})

@bp.route('/search/autocomplete')
def search_autocomplete():
    """Search autocomplete suggestions."""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify({'suggestions': []})
    
    # Get product suggestions
    products = Product.query.filter(
        and_(
            Product.status == ProductStatus.ACTIVE,
            Product.name.ilike(f'%{query}%')
        )
    ).limit(5).all()
    
    suggestions = []
    for product in products:
        suggestions.append({
            'type': 'product',
            'name': product.name,
            'url': f"/product/{product.slug}/",
            'image': product.get_main_image(),
            'price': float(product.price)
        })
    
    return jsonify({'suggestions': suggestions})

@bp.route('/cart/add', methods=['POST'])
def cart_add():
    """Add item to cart via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    variant_id = data.get('variant_id')
    quantity = data.get('quantity', 1)
    
    if not variant_id or quantity <= 0:
        return jsonify({'error': 'Invalid variant or quantity'}), 400
    
    # Get variant
    variant = ProductVariant.query.get(variant_id)
    if not variant or variant.product.status != ProductStatus.ACTIVE:
        return jsonify({'error': 'Product not available'}), 404
    
    # Check inventory
    if variant.product.track_inventory and variant.inventory_quantity < quantity:
        return jsonify({
            'error': f'Only {variant.inventory_quantity} items available'
        }), 400
    
    try:
        # Get or create cart
        if current_user.is_authenticated:
            cart = Cart.get_or_create(user=current_user)
        else:
            from flask import session
            session_key = session.get('cart_session_key')
            if not session_key:
                import uuid
                session_key = str(uuid.uuid4())
                session['cart_session_key'] = session_key
            cart = Cart.get_or_create(session_key=session_key)
        
        # Add item
        cart.add_item(variant, quantity)
        
        return jsonify({
            'success': True,
            'message': 'Item added to cart',
            'cart_count': cart.get_total_quantity(),
            'cart_subtotal': float(cart.get_subtotal())
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Error adding to cart: {str(e)}')
        return jsonify({'error': 'Failed to add item to cart'}), 500

@bp.route('/cart/update', methods=['POST'])
def cart_update():
    """Update cart item quantity via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    variant_id = data.get('variant_id')
    quantity = data.get('quantity', 0)
    
    if not variant_id:
        return jsonify({'error': 'Invalid variant ID'}), 400
    
    try:
        # Get cart
        if current_user.is_authenticated:
            cart = Cart.get_or_create(user=current_user)
        else:
            from flask import session
            session_key = session.get('cart_session_key')
            if not session_key:
                return jsonify({'error': 'Cart not found'}), 404
            cart = Cart.get_or_create(session_key=session_key)
        
        if quantity > 0:
            # Check inventory
            variant = ProductVariant.query.get(variant_id)
            if variant and variant.product.track_inventory and variant.inventory_quantity < quantity:
                return jsonify({
                    'error': f'Only {variant.inventory_quantity} items available'
                }), 400
            
            cart.update_item_quantity(variant_id, quantity)
        else:
            cart.remove_item(variant_id)
        
        return jsonify({
            'success': True,
            'message': 'Cart updated',
            'cart_count': cart.get_total_quantity(),
            'cart_subtotal': float(cart.get_subtotal())
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Error updating cart: {str(e)}')
        return jsonify({'error': 'Failed to update cart'}), 500

@bp.route('/cart/remove', methods=['POST'])
def cart_remove():
    """Remove item from cart via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    variant_id = data.get('variant_id')
    
    if not variant_id:
        return jsonify({'error': 'Invalid variant ID'}), 400
    
    try:
        # Get cart
        if current_user.is_authenticated:
            cart = Cart.get_or_create(user=current_user)
        else:
            from flask import session
            session_key = session.get('cart_session_key')
            if not session_key:
                return jsonify({'error': 'Cart not found'}), 404
            cart = Cart.get_or_create(session_key=session_key)
        
        cart.remove_item(variant_id)
        
        return jsonify({
            'success': True,
            'message': 'Item removed from cart',
            'cart_count': cart.get_total_quantity(),
            'cart_subtotal': float(cart.get_subtotal())
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Error removing from cart: {str(e)}')
        return jsonify({'error': 'Failed to remove item from cart'}), 500

@bp.route('/auth/login', methods=['POST'])
def auth_login():
    """Login via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    user = User.query.filter_by(email=email).first()
    
    if user and user.check_password(password):
        if not user.is_active:
            return jsonify({'error': 'Account deactivated'}), 403
        
        from flask_login import login_user
        login_user(user)
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'user': {
                'id': user.id,
                'name': user.full_name,
                'email': user.email,
                'is_staff': user.is_staff
            }
        })
    
    return jsonify({'error': 'Invalid credentials'}), 401

@bp.route('/auth/register', methods=['POST'])
def auth_register():
    """Register via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    full_name = data.get('full_name')
    email = data.get('email')
    password = data.get('password')
    
    if not all([full_name, email, password]):
        return jsonify({'error': 'All fields required'}), 400
    
    # Check if user exists
    if User.query.filter_by(email=email).first():
        return jsonify({'error': 'Email already registered'}), 409
    
    try:
        from app.models.user import UserRole
        
        user = User(
            full_name=full_name,
            email=email,
            role=UserRole.CUSTOMER,
            is_active=True
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Registration successful'
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Registration error: {str(e)}')
        return jsonify({'error': 'Registration failed'}), 500

@bp.route('/checkout', methods=['POST'])
def checkout():
    """Process checkout via API."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Invalid data'}), 400
    
    # This would implement the full checkout logic
    # For now, return a placeholder response
    return jsonify({
        'success': True,
        'message': 'Checkout endpoint - implementation needed',
        'order_id': None
    })