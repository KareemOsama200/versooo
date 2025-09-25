"""
Order and order item models.
"""
from datetime import datetime
from enum import Enum
from decimal import Decimal
from app import db

class OrderStatus(Enum):
    """Order status enumeration."""
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"

class PaymentMethod(Enum):
    """Payment method enumeration."""
    COD = "cod"  # Cash on Delivery
    WALLET = "wallet"  # Site Wallet
    STRIPE = "stripe"  # Stripe Payment

class PaymentStatus(Enum):
    """Payment status enumeration."""
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"

class Order(db.Model):
    """Order model."""
    __tablename__ = 'orders'
    
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Null for guest orders
    
    # Order status
    status = db.Column(db.Enum(OrderStatus), default=OrderStatus.PENDING, nullable=False)
    payment_status = db.Column(db.Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    payment_method = db.Column(db.Enum(PaymentMethod), nullable=False)
    
    # Customer information snapshot (for historical record)
    customer_email = db.Column(db.String(120), nullable=False)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(20), nullable=True)
    
    # Shipping address snapshot
    shipping_name = db.Column(db.String(100), nullable=False)
    shipping_phone = db.Column(db.String(20), nullable=True)
    shipping_address_line1 = db.Column(db.String(255), nullable=False)
    shipping_address_line2 = db.Column(db.String(255), nullable=True)
    shipping_city = db.Column(db.String(100), nullable=False)
    shipping_region = db.Column(db.String(100), nullable=False)
    shipping_postal_code = db.Column(db.String(20), nullable=False)
    shipping_country = db.Column(db.String(100), nullable=False)
    shipping_latitude = db.Column(db.Numeric(10, 8), nullable=True)
    shipping_longitude = db.Column(db.Numeric(11, 8), nullable=True)
    
    # Order totals
    subtotal = db.Column(db.Numeric(10, 2), nullable=False)
    shipping_cost = db.Column(db.Numeric(10, 2), default=0.00)
    tax_amount = db.Column(db.Numeric(10, 2), default=0.00)
    discount_amount = db.Column(db.Numeric(10, 2), default=0.00)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    
    # Coupon information
    coupon_code = db.Column(db.String(50), nullable=True)
    coupon_discount = db.Column(db.Numeric(10, 2), default=0.00)
    
    # Payment information
    payment_transaction_id = db.Column(db.String(255), nullable=True)
    payment_details = db.Column(db.JSON, nullable=True)  # Store additional payment info
    
    # Notes
    customer_notes = db.Column(db.Text, nullable=True)
    internal_notes = db.Column(db.Text, nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    shipped_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    items = db.relationship('OrderItem', backref='order', lazy='dynamic', cascade='all, delete-orphan')
    status_logs = db.relationship('OrderStatusLog', backref='order', lazy='dynamic', cascade='all, delete-orphan')
    
    def __init__(self, **kwargs):
        super(Order, self).__init__(**kwargs)
        if not self.order_number:
            self.order_number = self.generate_order_number()
    
    @staticmethod
    def generate_order_number():
        """Generate unique order number."""
        import uuid
        timestamp = datetime.utcnow().strftime('%Y%m%d')
        unique_id = str(uuid.uuid4())[:8].upper()
        return f"VO-{timestamp}-{unique_id}"
    
    def add_status_log(self, new_status, notes=None, staff_user=None):
        """Add status change log."""
        log = OrderStatusLog(
            order_id=self.id,
            old_status=self.status,
            new_status=new_status,
            notes=notes,
            staff_user_id=staff_user.id if staff_user else None
        )
        db.session.add(log)
        
        self.status = new_status
        self.updated_at = datetime.utcnow()
        
        # Update specific timestamps
        if new_status == OrderStatus.SHIPPED:
            self.shipped_at = datetime.utcnow()
        elif new_status == OrderStatus.DELIVERED:
            self.delivered_at = datetime.utcnow()
        
        db.session.commit()
    
    def calculate_totals(self):
        """Calculate order totals from items."""
        self.subtotal = sum(item.get_total_price() for item in self.items)
        
        # Apply coupon discount
        if self.coupon_discount:
            self.discount_amount = self.coupon_discount
        
        # Calculate tax (if applicable)
        # This is a simple implementation - you might want more complex tax logic
        tax_rate = Decimal('0.1')  # 10% tax rate
        self.tax_amount = (self.subtotal - self.discount_amount) * tax_rate
        
        # Calculate total
        self.total_amount = (self.subtotal + 
                           self.shipping_cost + 
                           self.tax_amount - 
                           self.discount_amount)
        
        return self.total_amount
    
    def can_be_cancelled(self):
        """Check if order can be cancelled."""
        return self.status in [OrderStatus.PENDING, OrderStatus.CONFIRMED]
    
    def can_be_refunded(self):
        """Check if order can be refunded."""
        return (self.status in [OrderStatus.DELIVERED, OrderStatus.SHIPPED] and
                self.payment_status == PaymentStatus.PAID)
    
    @property
    def shipping_address(self):
        """Get formatted shipping address."""
        address_parts = [
            self.shipping_address_line1,
            self.shipping_address_line2,
            self.shipping_city,
            self.shipping_region,
            self.shipping_postal_code,
            self.shipping_country
        ]
        return ', '.join(filter(None, address_parts))
    
    def __repr__(self):
        return f'<Order {self.order_number}>'

class OrderItem(db.Model):
    """Order item model - snapshot of product at time of order."""
    __tablename__ = 'order_items'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    
    # Product snapshot
    product_id = db.Column(db.Integer, nullable=False)  # Reference, not FK (for historical data)
    product_variant_id = db.Column(db.Integer, nullable=True)  # Reference, not FK
    product_name = db.Column(db.String(200), nullable=False)
    product_sku = db.Column(db.String(100), nullable=True)
    variant_size = db.Column(db.String(50), nullable=True)
    variant_color = db.Column(db.String(50), nullable=True)
    
    # Pricing snapshot
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_total_price(self):
        """Get total price for this order item."""
        return self.quantity * self.unit_price
    
    @property
    def variant_display_name(self):
        """Get display name for variant."""
        parts = []
        if self.variant_size:
            parts.append(f"Size: {self.variant_size}")
        if self.variant_color:
            parts.append(f"Color: {self.variant_color}")
        return " / ".join(parts) if parts else "Default"
    
    def __repr__(self):
        return f'<OrderItem {self.product_name} x {self.quantity}>'

class OrderStatusLog(db.Model):
    """Order status change log."""
    __tablename__ = 'order_status_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    old_status = db.Column(db.Enum(OrderStatus), nullable=True)
    new_status = db.Column(db.Enum(OrderStatus), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    staff_user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    staff_user = db.relationship('User', backref='order_status_logs')
    
    def __repr__(self):
        return f'<OrderStatusLog Order:{self.order_id} {self.old_status} -> {self.new_status}>'