"""
User model with role-based permissions.
"""
from datetime import datetime
from enum import Enum
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class UserRole(Enum):
    """User roles with hierarchical permissions."""
    CUSTOMER = "customer"
    EMPLOYEE = "employee"
    MANAGER = "manager"
    ADMIN = "admin"
    
    @classmethod
    def get_hierarchy_level(cls, role):
        """Get numeric level for role comparison."""
        levels = {
            cls.CUSTOMER: 0,
            cls.EMPLOYEE: 1,
            cls.MANAGER: 2,
            cls.ADMIN: 3
        }
        return levels.get(role, 0)

class User(UserMixin, db.Model):
    """User model with authentication and permissions."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    username = db.Column(db.String(80), unique=True, nullable=True, index=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(UserRole), default=UserRole.CUSTOMER, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    wallet_balance = db.Column(db.Numeric(10, 2), default=0.00)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Staff permissions (only relevant for staff roles)
    can_create_product = db.Column(db.Boolean, default=False)
    can_edit_product = db.Column(db.Boolean, default=False)
    can_view_orders = db.Column(db.Boolean, default=False)
    can_manage_staff = db.Column(db.Boolean, default=False)
    can_refund = db.Column(db.Boolean, default=False)
    can_export_data = db.Column(db.Boolean, default=False)
    
    # Relationships
    orders = db.relationship('Order', backref='customer', lazy='dynamic')
    carts = db.relationship('Cart', backref='user', lazy='dynamic')
    staff_actions = db.relationship('StaffActionLog', backref='staff_user', lazy='dynamic')
    
    def set_password(self, password):
        """Hash and set password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash."""
        return check_password_hash(self.password_hash, password)
    
    @property
    def is_staff(self):
        """Check if user is staff member."""
        return self.role in [UserRole.EMPLOYEE, UserRole.MANAGER, UserRole.ADMIN]
    
    @property
    def is_admin(self):
        """Check if user is admin."""
        return self.role == UserRole.ADMIN
    
    @property
    def is_manager_or_admin(self):
        """Check if user is manager or admin."""
        return self.role in [UserRole.MANAGER, UserRole.ADMIN]
    
    def can_manage_user(self, target_user):
        """Check if this user can manage another user."""
        if not self.is_staff:
            return False
        
        # Admins can manage everyone except other admins (unless it's themselves)
        if self.is_admin:
            return target_user.role != UserRole.ADMIN or target_user.id == self.id
        
        # Managers can manage employees and customers
        if self.role == UserRole.MANAGER:
            return target_user.role in [UserRole.EMPLOYEE, UserRole.CUSTOMER]
        
        # Employees can only manage customers
        if self.role == UserRole.EMPLOYEE:
            return target_user.role == UserRole.CUSTOMER
        
        return False
    
    def can_delete_user(self, target_user):
        """Check if this user can delete another user."""
        # Only admins can delete users, and not other admins
        return (self.is_admin and 
                target_user.role != UserRole.ADMIN and 
                target_user.id != self.id)
    
    def has_permission(self, permission):
        """Check if user has specific permission."""
        if self.role == UserRole.ADMIN:
            return True  # Admins have all permissions
        
        if not self.is_staff:
            return False  # Regular customers have no staff permissions
        
        return getattr(self, permission, False)
    
    def get_cart(self):
        """Get or create user's cart."""
        from app.models.cart import Cart
        return Cart.get_or_create(user=self)
    
    def __repr__(self):
        return f'<User {self.email}>'