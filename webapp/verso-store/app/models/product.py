"""
Product models for the e-commerce store.
"""
from datetime import datetime, timedelta
from enum import Enum
from flask import current_app
from sqlalchemy import func
from app import db

class ProductStatus(Enum):
    """Product status enumeration."""
    ACTIVE = "active"
    DRAFT = "draft" 
    ARCHIVED = "archived"

class MediaType(Enum):
    """Media type enumeration."""
    IMAGE = "image"
    VIDEO = "video"

class Product(db.Model):
    """Product model."""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    sku = db.Column(db.String(100), unique=True, nullable=True)
    description = db.Column(db.Text, nullable=True)
    short_description = db.Column(db.String(500), nullable=True)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    compare_at_price = db.Column(db.Numeric(10, 2), nullable=True)
    cost_price = db.Column(db.Numeric(10, 2), nullable=True)
    track_inventory = db.Column(db.Boolean, default=True)
    inventory_quantity = db.Column(db.Integer, default=0)
    status = db.Column(db.Enum(ProductStatus), default=ProductStatus.DRAFT)
    is_featured = db.Column(db.Boolean, default=False)
    weight = db.Column(db.Numeric(8, 2), nullable=True)  # in grams
    requires_shipping = db.Column(db.Boolean, default=True)
    taxable = db.Column(db.Boolean, default=True)
    
    # SEO fields
    meta_title = db.Column(db.String(200), nullable=True)
    meta_description = db.Column(db.String(300), nullable=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships
    variants = db.relationship('ProductVariant', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    media = db.relationship('ProductMedia', backref='product', lazy='dynamic', cascade='all, delete-orphan', order_by='ProductMedia.order_index')
    categories = db.relationship('Category', secondary='product_categories', backref='products')
    tags = db.relationship('Tag', secondary='product_tags', backref='products')
    
    def __init__(self, **kwargs):
        super(Product, self).__init__(**kwargs)
        if self.status == ProductStatus.ACTIVE and not self.published_at:
            self.published_at = datetime.utcnow()
    
    @property
    def is_new(self):
        """Check if product is new based on published date."""
        if not self.published_at:
            return False
        
        new_days = current_app.config.get('NEW_PRODUCT_DAYS', 30)
        cutoff_date = datetime.utcnow() - timedelta(days=new_days)
        return self.published_at > cutoff_date
    
    @property
    def discount_percentage(self):
        """Calculate discount percentage."""
        if self.compare_at_price and self.compare_at_price > self.price:
            return int(((self.compare_at_price - self.price) / self.compare_at_price) * 100)
        return 0
    
    @property
    def has_discount(self):
        """Check if product has a discount."""
        return self.discount_percentage > 0
    
    @property
    def is_in_stock(self):
        """Check if product has stock."""
        if not self.track_inventory:
            return True
        
        if self.variants.count() > 0:
            return any(variant.inventory_quantity > 0 for variant in self.variants)
        
        return self.inventory_quantity > 0
    
    @property
    def total_inventory(self):
        """Get total inventory across all variants."""
        if self.variants.count() > 0:
            return sum(variant.inventory_quantity for variant in self.variants)
        return self.inventory_quantity
    
    @property
    def is_low_stock(self):
        """Check if product has low stock."""
        threshold = current_app.config.get('LOW_STOCK_THRESHOLD', 10)
        return self.total_inventory <= threshold
    
    def get_main_image(self):
        """Get the main product image."""
        image = self.media.filter_by(media_type=MediaType.IMAGE).first()
        return image.file_path if image else None
    
    def get_images(self):
        """Get all product images."""
        return self.media.filter_by(media_type=MediaType.IMAGE).all()
    
    def get_videos(self):
        """Get all product videos."""
        return self.media.filter_by(media_type=MediaType.VIDEO).all()
    
    @staticmethod
    def generate_slug(name, product_id=None):
        """Generate unique slug from name."""
        import re
        slug = re.sub(r'[^\w\s-]', '', name.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        
        # Check for uniqueness
        query = Product.query.filter_by(slug=slug)
        if product_id:
            query = query.filter(Product.id != product_id)
        
        if query.first():
            # Append number if slug exists
            counter = 1
            while True:
                new_slug = f"{slug}-{counter}"
                query = Product.query.filter_by(slug=new_slug)
                if product_id:
                    query = query.filter(Product.id != product_id)
                if not query.first():
                    return new_slug
                counter += 1
        
        return slug
    
    def __repr__(self):
        return f'<Product {self.name}>'

class ProductVariant(db.Model):
    """Product variant model for different sizes/colors."""
    __tablename__ = 'product_variants'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    sku = db.Column(db.String(100), unique=True, nullable=True)
    size = db.Column(db.String(50), nullable=True)
    color = db.Column(db.String(50), nullable=True)
    price_override = db.Column(db.Numeric(10, 2), nullable=True)
    inventory_quantity = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    
    # Physical attributes
    weight_override = db.Column(db.Numeric(8, 2), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @property
    def effective_price(self):
        """Get effective price (override or product price)."""
        return self.price_override if self.price_override else self.product.price
    
    @property
    def is_in_stock(self):
        """Check if variant is in stock."""
        return self.inventory_quantity > 0
    
    @property
    def display_name(self):
        """Get display name for variant."""
        parts = []
        if self.size:
            parts.append(f"Size: {self.size}")
        if self.color:
            parts.append(f"Color: {self.color}")
        return " / ".join(parts) if parts else "Default"
    
    def __repr__(self):
        return f'<ProductVariant {self.product.name} - {self.display_name}>'

class ProductMedia(db.Model):
    """Product media (images and videos)."""
    __tablename__ = 'product_media'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    media_type = db.Column(db.Enum(MediaType), nullable=False)
    alt_text = db.Column(db.String(200), nullable=True)
    order_index = db.Column(db.Integer, default=0)
    file_size = db.Column(db.Integer, nullable=True)  # in bytes
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    @property
    def is_image(self):
        return self.media_type == MediaType.IMAGE
    
    @property
    def is_video(self):
        return self.media_type == MediaType.VIDEO
    
    def __repr__(self):
        return f'<ProductMedia {self.filename}>'

class Category(db.Model):
    """Product category model."""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    order_index = db.Column(db.Integer, default=0)
    
    # SEO
    meta_title = db.Column(db.String(200), nullable=True)
    meta_description = db.Column(db.String(300), nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Self-referential relationship
    children = db.relationship('Category', backref=db.backref('parent', remote_side=[id]))
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Tag(db.Model):
    """Product tag model."""
    __tablename__ = 'tags'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    slug = db.Column(db.String(50), unique=True, nullable=False)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Tag {self.name}>'

# Association tables
product_categories = db.Table('product_categories',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('category_id', db.Integer, db.ForeignKey('categories.id'), primary_key=True)
)

product_tags = db.Table('product_tags',
    db.Column('product_id', db.Integer, db.ForeignKey('products.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tags.id'), primary_key=True)
)