"""
Tests for shopping cart functionality.
"""
import pytest
import json
from app.models.product import Product, ProductVariant, ProductStatus
from app.models.cart import Cart, CartItem
from app import db


@pytest.fixture
def sample_product(app):
    """Create a sample product with variants for testing."""
    with app.app_context():
        product = Product(
            name='Test T-Shirt',
            slug='test-t-shirt',
            sku='TEST-TSH-001',
            description='A test t-shirt for testing',
            price=25.99,
            status=ProductStatus.ACTIVE,
            track_inventory=True,
            inventory_quantity=50
        )
        db.session.add(product)
        db.session.flush()  # Get product ID
        
        # Add variants
        variant_m = ProductVariant(
            product_id=product.id,
            sku='TEST-TSH-001-M',
            size='M',
            color='Blue',
            inventory_quantity=20
        )
        variant_l = ProductVariant(
            product_id=product.id,
            sku='TEST-TSH-001-L',
            size='L',
            color='Blue',
            inventory_quantity=15
        )
        
        db.session.add_all([variant_m, variant_l])
        db.session.commit()
        
        return product


class TestCart:
    """Test shopping cart functionality."""
    
    def test_cart_page_empty(self, client):
        """Test empty cart page."""
        response = client.get('/cart/')
        assert response.status_code == 200
        assert b'Your cart is empty' in response.data
    
    def test_add_item_to_cart_guest(self, client, sample_product):
        """Test adding item to cart as guest user."""
        variant = sample_product.variants.first()
        
        response = client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 2
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Added' in response.data and b'cart' in response.data
    
    def test_add_item_to_cart_authenticated(self, client, customer_user, sample_product):
        """Test adding item to cart as authenticated user."""
        # Login first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        variant = sample_product.variants.first()
        
        response = client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 1
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Added' in response.data and b'cart' in response.data
        
        # Verify cart in database
        cart = Cart.query.filter_by(user_id=customer_user.id).first()
        assert cart is not None
        assert cart.get_total_quantity() == 1
    
    def test_add_invalid_variant(self, client):
        """Test adding invalid variant to cart."""
        response = client.post('/cart/add', data={
            'variant_id': 99999,  # Non-existent variant
            'quantity': 1
        }, follow_redirects=True)
        
        assert response.status_code == 404
    
    def test_add_zero_quantity(self, client, sample_product):
        """Test adding zero quantity to cart."""
        variant = sample_product.variants.first()
        
        response = client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 0
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Invalid' in response.data
    
    def test_add_exceeds_inventory(self, client, sample_product):
        """Test adding quantity that exceeds inventory."""
        variant = sample_product.variants.first()
        
        response = client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 999  # Exceeds inventory
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'available' in response.data
    
    def test_update_cart_item(self, client, customer_user, sample_product):
        """Test updating cart item quantity."""
        # Login and add item first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        variant = sample_product.variants.first()
        client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 1
        })
        
        # Update quantity
        response = client.post('/cart/update', data={
            'variant_id': variant.id,
            'quantity': 3
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Cart updated' in response.data
        
        # Verify quantity in database
        cart = Cart.query.filter_by(user_id=customer_user.id).first()
        assert cart.get_total_quantity() == 3
    
    def test_remove_cart_item(self, client, customer_user, sample_product):
        """Test removing item from cart."""
        # Login and add item first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        variant = sample_product.variants.first()
        client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 1
        })
        
        # Remove item
        response = client.post('/cart/remove', data={
            'variant_id': variant.id
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Item removed' in response.data
        
        # Verify cart is empty
        cart = Cart.query.filter_by(user_id=customer_user.id).first()
        assert cart.is_empty()
    
    def test_clear_cart(self, client, customer_user, sample_product):
        """Test clearing entire cart."""
        # Login and add multiple items
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        for variant in sample_product.variants:
            client.post('/cart/add', data={
                'variant_id': variant.id,
                'quantity': 1
            })
        
        # Clear cart
        response = client.post('/cart/clear', follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Cart cleared' in response.data
        
        # Verify cart is empty
        cart = Cart.query.filter_by(user_id=customer_user.id).first()
        assert cart.is_empty()


class TestCartAPI:
    """Test cart API endpoints."""
    
    def test_api_add_to_cart(self, client, sample_product):
        """Test adding item via API."""
        variant = sample_product.variants.first()
        
        response = client.post('/api/cart/add', 
                              data=json.dumps({
                                  'variant_id': variant.id,
                                  'quantity': 2
                              }),
                              content_type='application/json')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['success'] is True
        assert data['cart_count'] == 2
    
    def test_api_add_invalid_data(self, client):
        """Test API with invalid data."""
        response = client.post('/api/cart/add', 
                              data=json.dumps({
                                  'variant_id': 'invalid',
                                  'quantity': -1
                              }),
                              content_type='application/json')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert data['success'] is False
    
    def test_api_cart_count(self, client, customer_user, sample_product):
        """Test getting cart count via API."""
        # Add items to cart first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        variant = sample_product.variants.first()
        client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 3
        })
        
        # Get cart count
        response = client.get('/cart/api/count')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['count'] == 3
    
    def test_mini_cart_api(self, client, customer_user, sample_product):
        """Test mini cart API endpoint."""
        # Add items first
        client.post('/auth/login', data={
            'email': 'customer@test.com',
            'password': 'customer123'
        })
        
        variant = sample_product.variants.first()
        client.post('/cart/add', data={
            'variant_id': variant.id,
            'quantity': 2
        })
        
        # Get mini cart data
        response = client.get('/cart/api/mini-cart')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['total_quantity'] == 2
        assert len(data['items']) == 1
        assert data['items'][0]['product_name'] == 'Test T-Shirt'


class TestCartCalculations:
    """Test cart calculation methods."""
    
    def test_cart_subtotal_calculation(self, app, customer_user, sample_product):
        """Test cart subtotal calculation."""
        with app.app_context():
            cart = Cart.get_or_create(user=customer_user)
            variant = sample_product.variants.first()
            
            # Add item with quantity 2
            cart.add_item(variant, 2)
            
            expected_subtotal = variant.effective_price * 2
            assert float(cart.get_subtotal()) == float(expected_subtotal)
    
    def test_cart_total_quantity(self, app, customer_user, sample_product):
        """Test cart total quantity calculation."""
        with app.app_context():
            cart = Cart.get_or_create(user=customer_user)
            
            # Add different variants
            for i, variant in enumerate(sample_product.variants):
                cart.add_item(variant, i + 1)
            
            expected_quantity = sum(i + 1 for i in range(len(sample_product.variants.all())))
            assert cart.get_total_quantity() == expected_quantity