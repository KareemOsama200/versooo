"""
Shopping cart models.
"""
from datetime import datetime
from app import db

class Cart(db.Model):
    """Shopping cart model."""
    __tablename__ = 'carts'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Null for guest carts
    session_key = db.Column(db.String(255), nullable=True, index=True)  # For guest sessions
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('CartItem', backref='cart', lazy='dynamic', cascade='all, delete-orphan')
    
    @staticmethod
    def get_or_create(user=None, session_key=None):
        """Get or create cart for user or session."""
        if user:
            cart = Cart.query.filter_by(user_id=user.id).first()
            if not cart:
                cart = Cart(user_id=user.id)
                db.session.add(cart)
                db.session.commit()
        elif session_key:
            cart = Cart.query.filter_by(session_key=session_key).first()
            if not cart:
                cart = Cart(session_key=session_key)
                db.session.add(cart)
                db.session.commit()
        else:
            raise ValueError("Either user or session_key must be provided")
        
        return cart
    
    def add_item(self, product_variant, quantity=1):
        """Add item to cart or update quantity if exists."""
        existing_item = self.items.filter_by(
            product_variant_id=product_variant.id
        ).first()
        
        if existing_item:
            existing_item.quantity += quantity
            existing_item.updated_at = datetime.utcnow()
        else:
            new_item = CartItem(
                cart_id=self.id,
                product_variant_id=product_variant.id,
                quantity=quantity,
                unit_price=product_variant.effective_price
            )
            db.session.add(new_item)
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
        return True
    
    def remove_item(self, product_variant_id):
        """Remove item from cart."""
        item = self.items.filter_by(product_variant_id=product_variant_id).first()
        if item:
            db.session.delete(item)
            self.updated_at = datetime.utcnow()
            db.session.commit()
            return True
        return False
    
    def update_item_quantity(self, product_variant_id, quantity):
        """Update item quantity."""
        if quantity <= 0:
            return self.remove_item(product_variant_id)
        
        item = self.items.filter_by(product_variant_id=product_variant_id).first()
        if item:
            item.quantity = quantity
            item.updated_at = datetime.utcnow()
            self.updated_at = datetime.utcnow()
            db.session.commit()
            return True
        return False
    
    def clear(self):
        """Remove all items from cart."""
        self.items.delete()
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def get_total_quantity(self):
        """Get total quantity of items in cart."""
        return sum(item.quantity for item in self.items)
    
    def get_subtotal(self):
        """Get cart subtotal."""
        return sum(item.get_total_price() for item in self.items)
    
    def get_total_items_count(self):
        """Get total number of different items in cart."""
        return self.items.count()
    
    def is_empty(self):
        """Check if cart is empty."""
        return self.items.count() == 0
    
    def merge_with(self, other_cart):
        """Merge another cart into this one."""
        for item in other_cart.items:
            self.add_item(item.product_variant, item.quantity)
        
        # Delete the other cart
        db.session.delete(other_cart)
        db.session.commit()
    
    def __repr__(self):
        return f'<Cart {self.id} - User: {self.user_id}>'

class CartItem(db.Model):
    """Shopping cart item model."""
    __tablename__ = 'cart_items'
    
    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), nullable=False)
    product_variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)  # Price at time of adding
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    product_variant = db.relationship('ProductVariant', backref='cart_items')
    
    def get_total_price(self):
        """Get total price for this cart item."""
        return self.quantity * self.unit_price
    
    def get_current_price(self):
        """Get current price of the product variant."""
        return self.product_variant.effective_price
    
    def has_price_changed(self):
        """Check if price has changed since adding to cart."""
        return self.unit_price != self.get_current_price()
    
    def update_price(self):
        """Update price to current variant price."""
        self.unit_price = self.get_current_price()
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    @property
    def product(self):
        """Get the product associated with this cart item."""
        return self.product_variant.product
    
    def __repr__(self):
        return f'<CartItem {self.product.name} x {self.quantity}>'