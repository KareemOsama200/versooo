"""
Test configuration and fixtures.
"""
import pytest
import tempfile
import os
from app import create_app, db
from app.models.user import User, UserRole


@pytest.fixture
def app():
    """Create and configure a new app instance for each test."""
    # Create a temporary file to isolate the database for each test
    db_fd, db_path = tempfile.mkstemp()
    
    app = create_app()
    app.config.update({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key'
    })
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    yield app
    
    # Clean up
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture
def client(app):
    """A test client for the app."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """A test runner for the app's Click commands."""
    return app.test_cli_runner()


@pytest.fixture
def admin_user(app):
    """Create an admin user for testing."""
    with app.app_context():
        admin = User(
            username='admin_test',
            email='admin@test.com',
            full_name='Test Admin',
            role=UserRole.ADMIN,
            is_active=True,
            can_create_product=True,
            can_edit_product=True,
            can_view_orders=True,
            can_manage_staff=True,
            can_refund=True,
            can_export_data=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        return admin


@pytest.fixture
def customer_user(app):
    """Create a customer user for testing."""
    with app.app_context():
        customer = User(
            username='customer_test',
            email='customer@test.com',
            full_name='Test Customer',
            role=UserRole.CUSTOMER,
            is_active=True
        )
        customer.set_password('customer123')
        db.session.add(customer)
        db.session.commit()
        return customer