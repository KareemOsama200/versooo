"""
Authentication routes.
"""
from flask import render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from urllib.parse import urlparse as url_parse
from app.blueprints.auth import bp
from app.models.user import User, UserRole
from app.models.audit import StaffActionLog, ActionType
from app import db

@bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login."""
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = request.form.get('remember', False)
        
        if not email or not password:
            flash('Please enter both email and password.', 'error')
            return render_template('auth/login.html')
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Please contact support.', 'error')
                return render_template('auth/login.html')
            
            login_user(user, remember=remember)
            
            # Log the login action for staff users
            if user.is_staff:
                StaffActionLog.log_login(
                    user=user,
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
            
            # Redirect to next page or appropriate default
            next_page = request.args.get('next')
            if not next_page or url_parse(next_page).netloc != '':
                if user.is_staff:
                    next_page = url_for('admin.dashboard')
                else:
                    next_page = url_for('main.home')
            
            flash(f'Welcome back, {user.full_name}!', 'success')
            return redirect(next_page)
        else:
            flash('Invalid email or password.', 'error')
    
    return render_template('auth/login.html')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    """User registration."""
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        accept_terms = request.form.get('accept_terms')
        
        # Validation
        if not all([full_name, email, password, confirm_password]):
            flash('Please fill in all required fields.', 'error')
            return render_template('auth/register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('auth/register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('auth/register.html')
        
        if not accept_terms:
            flash('You must accept the terms of service.', 'error')
            return render_template('auth/register.html')
        
        # Check if user already exists
        if User.query.filter_by(email=email).first():
            flash('An account with this email already exists.', 'error')
            return render_template('auth/register.html')
        
        # Create new user
        user = User(
            full_name=full_name,
            email=email,
            phone=phone,
            role=UserRole.CUSTOMER,
            is_active=True
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! You can now log in.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@bp.route('/logout')
@login_required
def logout():
    """User logout."""
    user_name = current_user.full_name
    
    # Log the logout action for staff users
    if current_user.is_staff:
        StaffActionLog.log_action(
            staff_user=current_user,
            action=ActionType.LOGOUT,
            description="User logged out",
            ip_address=request.remote_addr,
            user_agent=request.headers.get('User-Agent')
        )
    
    logout_user()
    flash(f'Goodbye, {user_name}!', 'info')
    return redirect(url_for('main.home'))

@bp.route('/password-reset', methods=['GET', 'POST'])
def password_reset_request():
    """Request password reset."""
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        
        if not email:
            flash('Please enter your email address.', 'error')
            return render_template('auth/password_reset_request.html')
        
        user = User.query.filter_by(email=email).first()
        
        if user:
            # In a real application, you would send an email with a reset token
            # For this demo, we'll just show a message
            flash('If an account with that email exists, password reset instructions have been sent.', 'info')
        else:
            # Don't reveal whether the email exists or not
            flash('If an account with that email exists, password reset instructions have been sent.', 'info')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/password_reset_request.html')

@bp.route('/profile')
@login_required
def profile():
    """User profile page."""
    return render_template('auth/profile.html')

@bp.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    """Edit user profile."""
    if request.method == 'POST':
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        
        if not full_name:
            flash('Full name is required.', 'error')
            return render_template('auth/edit_profile.html')
        
        current_user.full_name = full_name
        current_user.phone = phone
        
        db.session.commit()
        
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/edit_profile.html')

@bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Change password."""
    if request.method == 'POST':
        current_password = request.form.get('current_password')
        new_password = request.form.get('new_password')
        confirm_password = request.form.get('confirm_password')
        
        if not all([current_password, new_password, confirm_password]):
            flash('Please fill in all fields.', 'error')
            return render_template('auth/change_password.html')
        
        if not current_user.check_password(current_password):
            flash('Current password is incorrect.', 'error')
            return render_template('auth/change_password.html')
        
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            return render_template('auth/change_password.html')
        
        if len(new_password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return render_template('auth/change_password.html')
        
        current_user.set_password(new_password)
        db.session.commit()
        
        # Log password change for staff users
        if current_user.is_staff:
            StaffActionLog.log_action(
                staff_user=current_user,
                action=ActionType.PASSWORD_CHANGE,
                description="User changed password",
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
        
        flash('Password changed successfully.', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/change_password.html')

@bp.route('/orders')
@login_required
def order_history():
    """User order history."""
    page = request.args.get('page', 1, type=int)
    orders = current_user.orders.order_by(
        current_user.orders.property.mapper.class_.created_at.desc()
    ).paginate(page=page, per_page=10, error_out=False)
    
    return render_template('auth/order_history.html', orders=orders)

@bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    """Order detail page."""
    from app.models.order import Order
    
    order = Order.query.filter_by(id=order_id, customer_id=current_user.id).first_or_404()
    return render_template('auth/order_detail.html', order=order)

@bp.route('/addresses')
@login_required 
def addresses():
    """User addresses."""
    # This would be implemented with an Address model
    # For now, just show a placeholder
    return render_template('auth/addresses.html')

@bp.route('/wishlist')
@login_required
def wishlist():
    """User wishlist."""
    # This would be implemented with a Wishlist model
    # For now, just show a placeholder
    return render_template('auth/wishlist.html')