"""
Admin dashboard and management routes.
"""
from flask import render_template, request, redirect, url_for, flash, current_app, jsonify, send_file
from flask_login import login_required, current_user
from functools import wraps
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import os
import csv
import io
from app.blueprints.admin import bp
from app.models.user import User, UserRole
from app.models.product import Product, ProductVariant, ProductMedia, Category, Tag, ProductStatus, MediaType
from app.models.order import Order, OrderStatus, PaymentStatus
from app.models.contact import ContactMessage, MessageStatus
from app.models.settings import SiteSettings
from app.models.audit import StaffActionLog, ActionType
from app import db

def require_staff(f):
    """Decorator to require staff permissions."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_staff:
            flash('Access denied. Staff permissions required.', 'error')
            return redirect(url_for('main.home'))
        return f(*args, **kwargs)
    return decorated_function

def require_permission(permission):
    """Decorator to require specific permission."""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in.', 'error')
                return redirect(url_for('auth.login'))
            
            if not current_user.has_permission(permission):
                flash('Access denied. Insufficient permissions.', 'error')
                return redirect(url_for('admin.dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@bp.route('/dashboard')
@require_staff
def dashboard():
    """Admin dashboard."""
    # Calculate KPIs
    today = datetime.utcnow().date()
    thirty_days_ago = today - timedelta(days=30)
    
    # Revenue (last 30 days)
    revenue = db.session.query(func.sum(Order.total_amount)).filter(
        Order.created_at >= thirty_days_ago,
        Order.status.in_([OrderStatus.CONFIRMED, OrderStatus.PROCESSING, OrderStatus.SHIPPED, OrderStatus.DELIVERED])
    ).scalar() or 0
    
    # Orders count (last 30 days)
    orders_count = Order.query.filter(
        Order.created_at >= thirty_days_ago
    ).count()
    
    # Customers count (total)
    customers_count = User.query.filter_by(role=UserRole.CUSTOMER).count()
    
    # Low stock items
    low_stock_threshold = current_app.config.get('LOW_STOCK_THRESHOLD', 10)
    low_stock_products = Product.query.join(ProductVariant).filter(
        ProductVariant.inventory_quantity <= low_stock_threshold,
        Product.status == ProductStatus.ACTIVE
    ).distinct().limit(5).all()
    
    # Recent orders
    recent_orders = Order.query.order_by(desc(Order.created_at)).limit(10).all()
    
    # Unread contact messages
    unread_messages = ContactMessage.query.filter_by(status=MessageStatus.NEW).count()
    
    return render_template('admin/dashboard.html',
                         revenue=revenue,
                         orders_count=orders_count,
                         customers_count=customers_count,
                         low_stock_products=low_stock_products,
                         recent_orders=recent_orders,
                         unread_messages=unread_messages)

# Staff Management
@bp.route('/staff/')
@require_permission('can_manage_staff')
def staff_list():
    """List all staff members."""
    page = request.args.get('page', 1, type=int)
    staff = User.query.filter(
        User.role.in_([UserRole.EMPLOYEE, UserRole.MANAGER, UserRole.ADMIN])
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('admin/staff_list.html', staff=staff)

@bp.route('/staff/create', methods=['GET', 'POST'])
@require_permission('can_manage_staff')
def create_staff():
    """Create new staff member."""
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        role = request.form.get('role')
        password = request.form.get('password')
        
        # Permission checkboxes
        permissions = {
            'can_create_product': request.form.get('can_create_product') == 'on',
            'can_edit_product': request.form.get('can_edit_product') == 'on',
            'can_view_orders': request.form.get('can_view_orders') == 'on',
            'can_manage_staff': request.form.get('can_manage_staff') == 'on',
            'can_refund': request.form.get('can_refund') == 'on',
            'can_export_data': request.form.get('can_export_data') == 'on',
        }
        
        # Validation
        if not all([full_name, email, role, password]):
            flash('Please fill in all required fields.', 'error')
            return render_template('admin/create_staff.html')
        
        if User.query.filter_by(email=email).first():
            flash('A user with this email already exists.', 'error')
            return render_template('admin/create_staff.html')
        
        try:
            role_enum = UserRole(role)
        except ValueError:
            flash('Invalid role selected.', 'error')
            return render_template('admin/create_staff.html')
        
        # Security check: only admins can create admin users
        if role_enum == UserRole.ADMIN and not current_user.is_admin:
            flash('Only administrators can create admin users.', 'error')
            return render_template('admin/create_staff.html')
        
        # Create user
        user = User(
            full_name=full_name,
            email=email,
            role=role_enum,
            is_active=True,
            **permissions
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        # Log action
        StaffActionLog.log_user_action(
            staff_user=current_user,
            action=ActionType.CREATE,
            target_user=user,
            description=f"Created staff user with role {role}",
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        flash(f'Staff member {full_name} created successfully.', 'success')
        return redirect(url_for('admin.staff_list'))
    
    return render_template('admin/create_staff.html')

@bp.route('/staff/<int:user_id>/edit', methods=['GET', 'POST'])
@require_permission('can_manage_staff')
def edit_staff(user_id):
    """Edit staff member."""
    user = User.query.get_or_404(user_id)
    
    # Security check: can only edit users you can manage
    if not current_user.can_manage_user(user):
        flash('You cannot edit this user.', 'error')
        return redirect(url_for('admin.staff_list'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        role = request.form.get('role')
        is_active = request.form.get('is_active') == 'on'
        
        # Permission checkboxes
        permissions = {
            'can_create_product': request.form.get('can_create_product') == 'on',
            'can_edit_product': request.form.get('can_edit_product') == 'on',
            'can_view_orders': request.form.get('can_view_orders') == 'on',
            'can_manage_staff': request.form.get('can_manage_staff') == 'on',
            'can_refund': request.form.get('can_refund') == 'on',
            'can_export_data': request.form.get('can_export_data') == 'on',
        }
        
        old_values = {
            'full_name': user.full_name,
            'role': user.role.value,
            'is_active': user.is_active,
            'permissions': {k: getattr(user, k) for k in permissions.keys()}
        }
        
        # Update user
        user.full_name = full_name
        user.is_active = is_active
        
        try:
            role_enum = UserRole(role)
            # Security check for role changes
            if role_enum == UserRole.ADMIN and not current_user.is_admin:
                flash('Only administrators can assign admin role.', 'error')
                return render_template('admin/edit_staff.html', user=user)
            
            user.role = role_enum
        except ValueError:
            flash('Invalid role selected.', 'error')
            return render_template('admin/edit_staff.html', user=user)
        
        # Update permissions
        for perm, value in permissions.items():
            setattr(user, perm, value)
        
        db.session.commit()
        
        # Log action
        new_values = {
            'full_name': user.full_name,
            'role': user.role.value,
            'is_active': user.is_active,
            'permissions': {k: getattr(user, k) for k in permissions.keys()}
        }
        
        StaffActionLog.log_user_action(
            staff_user=current_user,
            action=ActionType.UPDATE,
            target_user=user,
            description=f"Updated staff user",
            old_values=old_values,
            new_values=new_values,
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        flash('Staff member updated successfully.', 'success')
        return redirect(url_for('admin.staff_list'))
    
    return render_template('admin/edit_staff.html', user=user)

# Product Management
@bp.route('/products/')
@require_permission('can_view_orders')  # Basic permission to view products
def product_list():
    """List all products."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Product.query
    
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    
    products = query.order_by(desc(Product.created_at)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/product_list.html', products=products, search=search)

@bp.route('/products/create', methods=['GET', 'POST'])
@require_permission('can_create_product')
def create_product():
    """Create new product."""
    if request.method == 'POST':
        name = request.form.get('name')
        sku = request.form.get('sku')
        description = request.form.get('description')
        short_description = request.form.get('short_description')
        price = request.form.get('price', type=float)
        compare_at_price = request.form.get('compare_at_price', type=float)
        status = request.form.get('status')
        is_featured = request.form.get('is_featured') == 'on'
        track_inventory = request.form.get('track_inventory') == 'on'
        
        # Validation
        if not all([name, price]):
            flash('Name and price are required.', 'error')
            return render_template('admin/create_product.html')
        
        try:
            status_enum = ProductStatus(status)
        except ValueError:
            flash('Invalid status selected.', 'error')
            return render_template('admin/create_product.html')
        
        # Generate slug
        slug = Product.generate_slug(name)
        
        # Create product
        product = Product(
            name=name,
            slug=slug,
            sku=sku,
            description=description,
            short_description=short_description,
            price=price,
            compare_at_price=compare_at_price,
            status=status_enum,
            is_featured=is_featured,
            track_inventory=track_inventory
        )
        
        if status_enum == ProductStatus.ACTIVE:
            product.published_at = datetime.utcnow()
        
        db.session.add(product)
        db.session.commit()
        
        # Log action
        StaffActionLog.log_product_action(
            staff_user=current_user,
            action=ActionType.PRODUCT_CREATE,
            product=product,
            description=f"Created product: {product.name}",
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        flash(f'Product "{name}" created successfully.', 'success')
        return redirect(url_for('admin.product_detail', product_id=product.id))
    
    return render_template('admin/create_product.html')

@bp.route('/products/<int:product_id>')
@require_permission('can_view_orders')
def product_detail(product_id):
    """Product detail page."""
    product = Product.query.get_or_404(product_id)
    return render_template('admin/product_detail.html', product=product)

# Orders Management
@bp.route('/orders/')
@require_permission('can_view_orders')
def order_list():
    """List all orders."""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status')
    
    query = Order.query
    
    if status_filter:
        try:
            status_enum = OrderStatus(status_filter)
            query = query.filter(Order.status == status_enum)
        except ValueError:
            pass
    
    orders = query.order_by(desc(Order.created_at)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/order_list.html', orders=orders, status_filter=status_filter)

@bp.route('/orders/<int:order_id>')
@require_permission('can_view_orders')
def order_detail(order_id):
    """Order detail page."""
    order = Order.query.get_or_404(order_id)
    return render_template('admin/order_detail.html', order=order)

@bp.route('/orders/<int:order_id>/status', methods=['POST'])
@require_permission('can_view_orders')
def update_order_status(order_id):
    """Update order status."""
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get('status')
    notes = request.form.get('notes')
    
    try:
        status_enum = OrderStatus(new_status)
        old_status = order.status
        
        order.add_status_log(status_enum, notes, current_user)
        
        # Log action
        StaffActionLog.log_order_action(
            staff_user=current_user,
            action=ActionType.ORDER_STATUS_CHANGE,
            order=order,
            description=f"Changed order status from {old_status.value} to {status_enum.value}",
            old_values={'status': old_status.value},
            new_values={'status': status_enum.value, 'notes': notes},
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        flash('Order status updated successfully.', 'success')
        
    except ValueError:
        flash('Invalid status selected.', 'error')
    
    return redirect(url_for('admin.order_detail', order_id=order_id))

# Contact Messages
@bp.route('/messages/')
@require_staff
def message_list():
    """List contact messages."""
    page = request.args.get('page', 1, type=int)
    messages = ContactMessage.query.order_by(desc(ContactMessage.created_at)).paginate(
        page=page, per_page=20, error_out=False
    )
    
    return render_template('admin/message_list.html', messages=messages)

@bp.route('/messages/<int:message_id>')
@require_staff
def message_detail(message_id):
    """Message detail page."""
    message = ContactMessage.query.get_or_404(message_id)
    message.mark_as_read()
    
    return render_template('admin/message_detail.html', message=message)

# Site Settings
@bp.route('/settings/', methods=['GET', 'POST'])
@require_staff
def site_settings():
    """Site settings page."""
    settings = SiteSettings.get_settings()
    
    if request.method == 'POST':
        # Update settings
        settings.update_settings(
            site_name=request.form.get('site_name'),
            site_tagline=request.form.get('site_tagline'),
            primary_color=request.form.get('primary_color'),
            secondary_color=request.form.get('secondary_color'),
            accent_color=request.form.get('accent_color'),
            new_product_days=int(request.form.get('new_product_days', 30)),
            low_stock_threshold=int(request.form.get('low_stock_threshold', 10)),
            default_shipping_cost=float(request.form.get('default_shipping_cost', 0)),
            tax_rate=float(request.form.get('tax_rate', 0.1)),
            admin_email=request.form.get('admin_email'),
            enable_reviews=request.form.get('enable_reviews') == 'on',
            enable_wishlist=request.form.get('enable_wishlist') == 'on',
            enable_guest_checkout=request.form.get('enable_guest_checkout') == 'on'
        )
        
        # Log action
        StaffActionLog.log_action(
            staff_user=current_user,
            action=ActionType.SETTINGS_UPDATE,
            description="Updated site settings",
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
        
        flash('Settings updated successfully.', 'success')
        return redirect(url_for('admin.site_settings'))
    
    return render_template('admin/settings.html', settings=settings)

# Data Export
@bp.route('/export/orders')
@require_permission('can_export_data')
def export_orders():
    """Export orders to CSV."""
    orders = Order.query.all()
    
    # Create CSV data
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Header
    writer.writerow(['Order Number', 'Customer', 'Email', 'Status', 'Total', 'Date'])
    
    # Data rows
    for order in orders:
        writer.writerow([
            order.order_number,
            order.customer_name,
            order.customer_email,
            order.status.value,
            float(order.total_amount),
            order.created_at.strftime('%Y-%m-%d %H:%M:%S')
        ])
    
    # Create file-like object
    output.seek(0)
    
    # Log action
    StaffActionLog.log_action(
        staff_user=current_user,
        action=ActionType.DATA_EXPORT,
        description="Exported orders data",
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent')
    )
    
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'orders_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.csv'
    )