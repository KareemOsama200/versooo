"""
Audit and logging models.
"""
from datetime import datetime
from enum import Enum
from app import db

class ActionType(Enum):
    """Staff action type enumeration."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    VIEW = "view"
    LOGIN = "login"
    LOGOUT = "logout"
    PASSWORD_CHANGE = "password_change"
    ROLE_CHANGE = "role_change"
    PERMISSION_CHANGE = "permission_change"
    PRODUCT_CREATE = "product_create"
    PRODUCT_UPDATE = "product_update"
    PRODUCT_DELETE = "product_delete"
    ORDER_STATUS_CHANGE = "order_status_change"
    ORDER_REFUND = "order_refund"
    DATA_EXPORT = "data_export"
    SETTINGS_UPDATE = "settings_update"

class StaffActionLog(db.Model):
    """Staff action audit log."""
    __tablename__ = 'staff_action_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    staff_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.Enum(ActionType), nullable=False)
    target_type = db.Column(db.String(50), nullable=True)  # 'user', 'product', 'order', etc.
    target_id = db.Column(db.Integer, nullable=True)
    target_name = db.Column(db.String(255), nullable=True)  # Human-readable name
    description = db.Column(db.Text, nullable=True)
    
    # Additional context data
    old_values = db.Column(db.JSON, nullable=True)  # Store old values for updates
    new_values = db.Column(db.JSON, nullable=True)  # Store new values for updates
    
    # Request context
    ip_address = db.Column(db.String(45), nullable=True)  # IPv4 or IPv6
    user_agent = db.Column(db.String(500), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @classmethod
    def log_action(cls, staff_user, action, target_type=None, target_id=None, 
                   target_name=None, description=None, old_values=None, 
                   new_values=None, ip_address=None, user_agent=None):
        """Log a staff action."""
        log = cls(
            staff_user_id=staff_user.id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            target_name=target_name,
            description=description,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
        db.session.add(log)
        db.session.commit()
        return log
    
    @classmethod
    def log_login(cls, user, ip_address=None, user_agent=None):
        """Log user login."""
        return cls.log_action(
            staff_user=user,
            action=ActionType.LOGIN,
            description=f"User logged in",
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def log_product_action(cls, staff_user, action, product, description=None, 
                          old_values=None, new_values=None, ip_address=None, user_agent=None):
        """Log product-related action."""
        return cls.log_action(
            staff_user=staff_user,
            action=action,
            target_type='product',
            target_id=product.id,
            target_name=product.name,
            description=description,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def log_order_action(cls, staff_user, action, order, description=None, 
                        old_values=None, new_values=None, ip_address=None, user_agent=None):
        """Log order-related action."""
        return cls.log_action(
            staff_user=staff_user,
            action=action,
            target_type='order',
            target_id=order.id,
            target_name=order.order_number,
            description=description,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    @classmethod
    def log_user_action(cls, staff_user, action, target_user, description=None, 
                       old_values=None, new_values=None, ip_address=None, user_agent=None):
        """Log user management action."""
        return cls.log_action(
            staff_user=staff_user,
            action=action,
            target_type='user',
            target_id=target_user.id,
            target_name=target_user.full_name,
            description=description,
            old_values=old_values,
            new_values=new_values,
            ip_address=ip_address,
            user_agent=user_agent
        )
    
    def __repr__(self):
        return f'<StaffActionLog {self.action.value} by {self.staff_user_id}>'