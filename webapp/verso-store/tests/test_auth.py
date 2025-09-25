"""
Tests for authentication functionality.
"""
import pytest
from flask import url_for
from app.models.user import User, UserRole
from app import db


class TestAuthentication:
    """Test user authentication."""
    
    def test_registration(self, client):
        """Test user registration."""
        response = client.post('/auth/register', data={
            'full_name': 'John Doe',
            'email': 'john@example.com',
            'phone': '555-0123',
            'password': 'password123',
            'confirm_password': 'password123',
            'accept_terms': 'on'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Registration successful' in response.data
        
        # Verify user was created in database
        user = User.query.filter_by(email='john@example.com').first()
        assert user is not None
        assert user.full_name == 'John Doe'
        assert user.role == UserRole.CUSTOMER
        assert user.check_password('password123')
    
    def test_registration_validation(self, client):
        """Test registration form validation."""
        # Test missing required fields
        response = client.post('/auth/register', data={
            'full_name': '',
            'email': 'invalid-email',
            'password': 'short',
            'confirm_password': 'different',
            'accept_terms': ''
        })
        
        assert response.status_code == 200
        assert b'Please fill in all required fields' in response.data
    
    def test_login_success(self, client, customer_user):
        """Test successful login."""
        response = client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123',
            'remember': False
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Welcome back' in response.data
    
    def test_login_invalid_credentials(self, client, customer_user):
        """Test login with invalid credentials."""
        response = client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'wrongpassword'
        })
        
        assert response.status_code == 200
        assert b'Invalid email or password' in response.data
    
    def test_login_inactive_user(self, client, customer_user):
        """Test login with deactivated user."""
        # Deactivate user
        customer_user.is_active = False
        db.session.commit()
        
        response = client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        assert response.status_code == 200
        assert b'deactivated' in response.data
    
    def test_logout(self, client, customer_user):
        """Test user logout."""
        # Login first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        # Then logout
        response = client.get('/auth/logout', follow_redirects=True)
        assert response.status_code == 200
        assert b'Goodbye' in response.data
    
    def test_admin_redirect(self, client, admin_user):
        """Test that admin users are redirected to admin dashboard after login."""
        response = client.post('/auth/login', data={
            'email': 'admin@test.com',
            'password': 'admin123'
        }, follow_redirects=False)
        
        assert response.status_code == 302
        assert '/admin/dashboard' in response.location


class TestAuthorization:
    """Test authorization and permissions."""
    
    def test_admin_dashboard_requires_staff(self, client, customer_user):
        """Test that admin dashboard requires staff permissions."""
        # Login as customer
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        # Try to access admin dashboard
        response = client.get('/admin/dashboard', follow_redirects=True)
        assert response.status_code == 200
        assert b'Access denied' in response.data
    
    def test_admin_dashboard_allows_staff(self, client, admin_user):
        """Test that admin dashboard allows staff access."""
        # Login as admin
        client.post('/auth/login', data={
            'email': 'admin@test.com',
            'password': 'admin123'
        })
        
        # Access admin dashboard
        response = client.get('/admin/dashboard')
        assert response.status_code == 200
        assert b'Admin Dashboard' in response.data or b'dashboard' in response.data
    
    def test_profile_requires_login(self, client):
        """Test that profile page requires authentication."""
        response = client.get('/auth/profile', follow_redirects=True)
        assert response.status_code == 200
        assert b'login' in response.data.lower()


class TestPasswordChange:
    """Test password change functionality."""
    
    def test_change_password_success(self, client, customer_user):
        """Test successful password change."""
        # Login first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        # Change password
        response = client.post('/auth/change-password', data={
            'current_password': 'customer123',
            'new_password': 'newpassword123',
            'confirm_password': 'newpassword123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Password changed successfully' in response.data
        
        # Verify password was actually changed
        customer_user = User.query.filter_by(email='customer@test.com').first()
        assert customer_user.check_password('newpassword123')
    
    def test_change_password_wrong_current(self, client, customer_user):
        """Test password change with wrong current password."""
        # Login first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        # Try to change password with wrong current password
        response = client.post('/auth/change-password', data={
            'current_password': 'wrongpassword',
            'new_password': 'newpassword123',
            'confirm_password': 'newpassword123'
        })
        
        assert response.status_code == 200
        assert b'Current password is incorrect' in response.data