"""
Site settings model.
"""
from datetime import datetime
from app import db

class SiteSettings(db.Model):
    """Site settings singleton model."""
    __tablename__ = 'site_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Site branding
    site_name = db.Column(db.String(100), default='Verso', nullable=False)
    site_tagline = db.Column(db.String(200), nullable=True)
    site_logo = db.Column(db.String(255), nullable=True)
    
    # Theme colors
    primary_color = db.Column(db.String(7), default='#000000')  # Hex color
    secondary_color = db.Column(db.String(7), default='#6B7280')
    accent_color = db.Column(db.String(7), default='#F59E0B')
    
    # Product settings
    new_product_days = db.Column(db.Integer, default=30)
    low_stock_threshold = db.Column(db.Integer, default=10)
    
    # Shipping & Tax
    default_shipping_cost = db.Column(db.Numeric(10, 2), default=0.00)
    free_shipping_threshold = db.Column(db.Numeric(10, 2), nullable=True)
    tax_rate = db.Column(db.Numeric(5, 4), default=0.1000)  # 10%
    tax_inclusive = db.Column(db.Boolean, default=False)
    
    # Email settings
    admin_email = db.Column(db.String(120), nullable=True)
    contact_email = db.Column(db.String(120), nullable=True)
    order_notification_email = db.Column(db.String(120), nullable=True)
    
    # Features toggles
    enable_reviews = db.Column(db.Boolean, default=True)
    enable_wishlist = db.Column(db.Boolean, default=True)
    enable_guest_checkout = db.Column(db.Boolean, default=True)
    enable_inventory_tracking = db.Column(db.Boolean, default=True)
    
    # SEO
    meta_title = db.Column(db.String(200), nullable=True)
    meta_description = db.Column(db.String(300), nullable=True)
    meta_keywords = db.Column(db.String(500), nullable=True)
    
    # Social media
    facebook_url = db.Column(db.String(255), nullable=True)
    twitter_url = db.Column(db.String(255), nullable=True)
    instagram_url = db.Column(db.String(255), nullable=True)
    
    # Business info
    business_name = db.Column(db.String(100), nullable=True)
    business_address = db.Column(db.Text, nullable=True)
    business_phone = db.Column(db.String(20), nullable=True)
    business_email = db.Column(db.String(120), nullable=True)
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    def get_settings(cls):
        """Get site settings (singleton pattern)."""
        settings = cls.query.first()
        if not settings:
            settings = cls()
            db.session.add(settings)
            db.session.commit()
        return settings
    
    def update_settings(self, **kwargs):
        """Update multiple settings at once."""
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def __repr__(self):
        return f'<SiteSettings {self.site_name}>'