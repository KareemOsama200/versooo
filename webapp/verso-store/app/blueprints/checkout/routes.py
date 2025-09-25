"""
Checkout process routes.
"""
from flask import render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import current_user, login_required
from decimal import Decimal
from app.blueprints.checkout import bp
from app.models.cart import Cart
from app.models.order import Order, OrderItem, OrderStatus, PaymentMethod, PaymentStatus
from app.models.user import User
from app import db

def get_cart():
    """Get cart for current user or session."""
    if current_user.is_authenticated:
        return Cart.get_or_create(user=current_user)
    else:
        session_key = session.get('cart_session_key')
        if session_key:
            return Cart.get_or_create(session_key=session_key)
    return None

@bp.route('/')
def index():
    """Checkout landing page - redirect to step 1."""
    return redirect(url_for('checkout.shipping'))

@bp.route('/shipping', methods=['GET', 'POST'])
def shipping():
    """Checkout step 1: Shipping information."""
    cart = get_cart()
    
    if not cart or cart.is_empty():
        flash('Your cart is empty.', 'error')
        return redirect(url_for('cart.index'))
    
    if request.method == 'POST':
        # Collect shipping information
        shipping_data = {
            'full_name': request.form.get('full_name'),
            'phone': request.form.get('phone'),
            'email': request.form.get('email'),
            'address_line1': request.form.get('address_line1'),
            'address_line2': request.form.get('address_line2'),
            'city': request.form.get('city'),
            'region': request.form.get('region'),
            'postal_code': request.form.get('postal_code'),
            'country': request.form.get('country'),
            'latitude': request.form.get('latitude', type=float),
            'longitude': request.form.get('longitude', type=float)
        }
        
        # Validation
        required_fields = ['full_name', 'email', 'address_line1', 'city', 'region', 'postal_code', 'country']
        if not all(shipping_data.get(field) for field in required_fields):
            flash('Please fill in all required fields.', 'error')
            return render_template('checkout/shipping.html', cart=cart, form_data=shipping_data)
        
        # Store shipping data in session
        session['checkout_shipping'] = shipping_data
        
        return redirect(url_for('checkout.payment'))
    
    # Pre-fill form with user data if logged in
    form_data = {}
    if current_user.is_authenticated:
        form_data = {
            'full_name': current_user.full_name,
            'email': current_user.email,
            'phone': current_user.phone
        }
    
    return render_template('checkout/shipping.html', cart=cart, form_data=form_data)

@bp.route('/payment', methods=['GET', 'POST'])
def payment():
    """Checkout step 2: Payment method."""
    cart = get_cart()
    
    if not cart or cart.is_empty():
        flash('Your cart is empty.', 'error')
        return redirect(url_for('cart.index'))
    
    # Check if shipping info is available
    shipping_data = session.get('checkout_shipping')
    if not shipping_data:
        flash('Please complete shipping information first.', 'error')
        return redirect(url_for('checkout.shipping'))
    
    if request.method == 'POST':
        payment_method = request.form.get('payment_method')
        coupon_code = request.form.get('coupon_code', '').strip()
        
        if payment_method not in ['cod', 'wallet', 'stripe']:
            flash('Please select a valid payment method.', 'error')
            return render_template('checkout/payment.html', cart=cart, shipping_data=shipping_data)
        
        # For wallet payment, check if user has sufficient balance
        if payment_method == 'wallet':
            if not current_user.is_authenticated:
                flash('Please log in to use wallet payment.', 'error')
                return render_template('checkout/payment.html', cart=cart, shipping_data=shipping_data)
            
            total_amount = cart.get_subtotal()  # This would include shipping, tax, etc.
            if current_user.wallet_balance < total_amount:
                flash('Insufficient wallet balance.', 'error')
                return render_template('checkout/payment.html', cart=cart, shipping_data=shipping_data)
        
        # Store payment data in session
        session['checkout_payment'] = {
            'method': payment_method,
            'coupon_code': coupon_code
        }
        
        return redirect(url_for('checkout.review'))
    
    return render_template('checkout/payment.html', cart=cart, shipping_data=shipping_data)

@bp.route('/review', methods=['GET', 'POST'])
def review():
    """Checkout step 3: Review and place order."""
    cart = get_cart()
    
    if not cart or cart.is_empty():
        flash('Your cart is empty.', 'error')
        return redirect(url_for('cart.index'))
    
    # Check if previous steps are completed
    shipping_data = session.get('checkout_shipping')
    payment_data = session.get('checkout_payment')
    
    if not shipping_data or not payment_data:
        flash('Please complete all checkout steps.', 'error')
        return redirect(url_for('checkout.shipping'))
    
    if request.method == 'POST':
        return place_order(cart, shipping_data, payment_data)
    
    # Calculate totals
    subtotal = cart.get_subtotal()
    shipping_cost = Decimal('0.00')  # Could be calculated based on shipping method
    tax_amount = subtotal * Decimal('0.1')  # 10% tax rate
    discount_amount = Decimal('0.00')  # Could be calculated from coupon
    total_amount = subtotal + shipping_cost + tax_amount - discount_amount
    
    order_summary = {
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'tax_amount': tax_amount,
        'discount_amount': discount_amount,
        'total_amount': total_amount
    }
    
    return render_template('checkout/review.html', 
                         cart=cart, 
                         shipping_data=shipping_data,
                         payment_data=payment_data,
                         order_summary=order_summary)

def place_order(cart, shipping_data, payment_data):
    """Place the order."""
    try:
        # Calculate totals
        subtotal = cart.get_subtotal()
        shipping_cost = Decimal('0.00')
        tax_amount = subtotal * Decimal('0.1')  # 10% tax
        discount_amount = Decimal('0.00')
        total_amount = subtotal + shipping_cost + tax_amount - discount_amount
        
        # Determine payment method enum
        payment_method_map = {
            'cod': PaymentMethod.COD,
            'wallet': PaymentMethod.WALLET,
            'stripe': PaymentMethod.STRIPE
        }
        
        payment_method = payment_method_map[payment_data['method']]
        
        # Create order
        order = Order(
            customer_id=current_user.id if current_user.is_authenticated else None,
            customer_email=shipping_data['email'],
            customer_name=shipping_data['full_name'],
            customer_phone=shipping_data.get('phone'),
            
            # Shipping address
            shipping_name=shipping_data['full_name'],
            shipping_phone=shipping_data.get('phone'),
            shipping_address_line1=shipping_data['address_line1'],
            shipping_address_line2=shipping_data.get('address_line2'),
            shipping_city=shipping_data['city'],
            shipping_region=shipping_data['region'],
            shipping_postal_code=shipping_data['postal_code'],
            shipping_country=shipping_data['country'],
            shipping_latitude=shipping_data.get('latitude'),
            shipping_longitude=shipping_data.get('longitude'),
            
            # Payment info
            payment_method=payment_method,
            payment_status=PaymentStatus.PENDING,
            
            # Order totals
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            tax_amount=tax_amount,
            discount_amount=discount_amount,
            total_amount=total_amount,
            
            # Coupon
            coupon_code=payment_data.get('coupon_code'),
            coupon_discount=discount_amount,
            
            status=OrderStatus.PENDING
        )
        
        db.session.add(order)
        db.session.flush()  # Get order ID
        
        # Create order items
        for cart_item in cart.items:
            order_item = OrderItem(
                order_id=order.id,
                product_id=cart_item.product_variant.product_id,
                product_variant_id=cart_item.product_variant_id,
                product_name=cart_item.product.name,
                product_sku=cart_item.product_variant.sku or cart_item.product.sku,
                variant_size=cart_item.product_variant.size,
                variant_color=cart_item.product_variant.color,
                unit_price=cart_item.unit_price,
                quantity=cart_item.quantity
            )
            db.session.add(order_item)
            
            # Update inventory
            if cart_item.product.track_inventory:
                cart_item.product_variant.inventory_quantity -= cart_item.quantity
        
        # Process payment
        if payment_method == PaymentMethod.WALLET and current_user.is_authenticated:
            # Deduct from wallet
            current_user.wallet_balance -= total_amount
            order.payment_status = PaymentStatus.PAID
            order.status = OrderStatus.CONFIRMED
        elif payment_method == PaymentMethod.COD:
            # COD - payment on delivery
            order.payment_status = PaymentStatus.PENDING
            order.status = OrderStatus.CONFIRMED
        elif payment_method == PaymentMethod.STRIPE:
            # Stripe integration would go here
            # For demo, we'll just mark as pending
            order.payment_status = PaymentStatus.PENDING
            order.status = OrderStatus.CONFIRMED
        
        # Clear cart
        cart.clear()
        
        # Clear checkout session data
        session.pop('checkout_shipping', None)
        session.pop('checkout_payment', None)
        
        db.session.commit()
        
        # Send confirmation email (would be implemented)
        # send_order_confirmation_email(order)
        
        flash(f'Order placed successfully! Your order number is {order.order_number}', 'success')
        return redirect(url_for('checkout.confirmation', order_id=order.id))
        
    except Exception as e:
        db.session.rollback()
        flash('An error occurred while placing your order. Please try again.', 'error')
        return redirect(url_for('checkout.review'))

@bp.route('/confirmation/<int:order_id>')
def confirmation(order_id):
    """Order confirmation page."""
    order = Order.query.get_or_404(order_id)
    
    # Security check - users can only view their own orders
    if current_user.is_authenticated:
        if order.customer_id != current_user.id:
            flash('Order not found.', 'error')
            return redirect(url_for('main.home'))
    else:
        # For guest orders, we could implement a token-based system
        # For now, just show the order if they have the direct link
        pass
    
    return render_template('checkout/confirmation.html', order=order)

# AJAX endpoints
@bp.route('/api/validate-address', methods=['POST'])
def validate_address():
    """Validate address and get coordinates."""
    data = request.get_json()
    
    # This would integrate with a geocoding service
    # For demo purposes, return mock coordinates
    return jsonify({
        'valid': True,
        'latitude': 40.7128,
        'longitude': -74.0060,
        'formatted_address': f"{data.get('address_line1', '')}, {data.get('city', '')}"
    })

@bp.route('/api/calculate-shipping', methods=['POST'])
def calculate_shipping():
    """Calculate shipping cost based on address."""
    data = request.get_json()
    
    # This would calculate shipping based on address and cart contents
    # For demo purposes, return a fixed rate
    return jsonify({
        'shipping_cost': 10.00,
        'estimated_delivery': '3-5 business days'
    })