"""
Contact and communication models.
"""
from datetime import datetime
from enum import Enum
from app import db

class MessageStatus(Enum):
    """Message status enumeration."""
    NEW = "new"
    READ = "read"
    REPLIED = "replied"
    CLOSED = "closed"

class ContactMessage(db.Model):
    """Contact form message model."""
    __tablename__ = 'contact_messages'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.Enum(MessageStatus), default=MessageStatus.NEW)
    
    # Optional user reference
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Response
    response = db.Column(db.Text, nullable=True)
    responded_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    responded_at = db.Column(db.DateTime, nullable=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='contact_messages')
    responded_by = db.relationship('User', foreign_keys=[responded_by_id], backref='message_responses')
    
    def mark_as_read(self):
        """Mark message as read."""
        if self.status == MessageStatus.NEW:
            self.status = MessageStatus.READ
            db.session.commit()
    
    def add_response(self, response_text, staff_user):
        """Add response to the message."""
        self.response = response_text
        self.responded_by_id = staff_user.id
        self.responded_at = datetime.utcnow()
        self.status = MessageStatus.REPLIED
        db.session.commit()
    
    def close(self):
        """Close the message."""
        self.status = MessageStatus.CLOSED
        db.session.commit()
    
    def __repr__(self):
        return f'<ContactMessage {self.subject} from {self.email}>'

class NewsletterSubscription(db.Model):
    """Newsletter subscription model."""
    __tablename__ = 'newsletter_subscriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True)
    
    # Optional user reference
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Subscription preferences
    source = db.Column(db.String(50), nullable=True)  # footer, checkout, etc.
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', backref='newsletter_subscription')
    
    @classmethod
    def subscribe(cls, email, user=None, source=None):
        """Subscribe email to newsletter."""
        existing = cls.query.filter_by(email=email).first()
        
        if existing:
            if not existing.is_active:
                existing.is_active = True
                existing.updated_at = datetime.utcnow()
                db.session.commit()
            return existing
        
        subscription = cls(
            email=email,
            user_id=user.id if user else None,
            source=source
        )
        db.session.add(subscription)
        db.session.commit()
        return subscription
    
    def unsubscribe(self):
        """Unsubscribe from newsletter."""
        self.is_active = False
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def __repr__(self):
        return f'<NewsletterSubscription {self.email}>'