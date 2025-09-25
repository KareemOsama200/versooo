"""
CLI commands for the Verso application.
"""
import os
import json
import csv
from datetime import datetime, timedelta
import click
from flask import current_app
from werkzeug.security import generate_password_hash
from app import db
from app.models.user import User, UserRole
from app.models.product import Product, ProductVariant, ProductMedia, Category, Tag, MediaType, ProductStatus
from app.models.order import Order, OrderItem, OrderStatus, PaymentMethod, PaymentStatus
from app.models.settings import SiteSettings
from app.models.contact import NewsletterSubscription

def register_cli_commands(app):
    """Register CLI commands with the Flask app."""
    
    @app.cli.command()
    @click.option('--username', default='admin', help='Admin username')
    @click.option('--password', default='admin123', help='Admin password')
    @click.option('--email', default='admin@verso-store.com', help='Admin email')
    @click.option('--name', default='System Administrator', help='Admin full name')
    def create_admin(username, password, email, name):
        """Create admin user."""
        try:
            # Check if admin already exists
            existing_admin = User.query.filter_by(email=email).first()
            if existing_admin:
                click.echo(f'Admin user with email {email} already exists!')
                return
            
            # Create admin user
            admin = User(
                username=username,
                email=email,
                full_name=name,
                role=UserRole.ADMIN,
                is_active=True,
                can_create_product=True,
                can_edit_product=True,
                can_view_orders=True,
                can_manage_staff=True,
                can_refund=True,
                can_export_data=True
            )
            admin.set_password(password)
            
            db.session.add(admin)
            db.session.commit()
            
            click.echo(f'Admin user created successfully!')
            click.echo(f'Username: {username}')
            click.echo(f'Email: {email}')
            click.echo(f'Password: {password}')
            click.echo('Please change the password after first login.')
            
        except Exception as e:
            click.echo(f'Error creating admin user: {str(e)}')
            db.session.rollback()
    
    @app.cli.command()
    def seed_demo_data():
        """Seed database with demo data."""
        try:
            click.echo('Seeding demo data...')
            
            # Create categories
            categories = [
                {'name': 'Men\'s Clothing', 'slug': 'mens-clothing'},
                {'name': 'Women\'s Clothing', 'slug': 'womens-clothing'},
                {'name': 'Accessories', 'slug': 'accessories'},
                {'name': 'Footwear', 'slug': 'footwear'}
            ]
            
            for cat_data in categories:
                existing = Category.query.filter_by(slug=cat_data['slug']).first()
                if not existing:
                    category = Category(**cat_data)
                    db.session.add(category)
            
            db.session.commit()
            
            # Create tags
            tags = ['new-arrival', 'bestseller', 'sale', 'limited-edition', 'organic']
            for tag_name in tags:
                existing = Tag.query.filter_by(name=tag_name).first()
                if not existing:
                    tag = Tag(name=tag_name, slug=tag_name)
                    db.session.add(tag)
            
            db.session.commit()
            
            # Create demo products
            demo_products = [
                {
                    'name': 'Classic Cotton T-Shirt',
                    'slug': 'classic-cotton-t-shirt',
                    'sku': 'VERSO-TSH-001',
                    'description': 'Premium quality cotton t-shirt with a comfortable fit. Made from 100% organic cotton.',
                    'short_description': 'Premium organic cotton t-shirt',
                    'price': 29.99,
                    'compare_at_price': 39.99,
                    'status': ProductStatus.ACTIVE,
                    'is_featured': True,
                    'inventory_quantity': 100,
                    'variants': [
                        {'size': 'S', 'color': 'Black', 'inventory_quantity': 25},
                        {'size': 'M', 'color': 'Black', 'inventory_quantity': 30},
                        {'size': 'L', 'color': 'Black', 'inventory_quantity': 20},
                        {'size': 'S', 'color': 'White', 'inventory_quantity': 25},
                        {'size': 'M', 'color': 'White', 'inventory_quantity': 30},
                        {'size': 'L', 'color': 'White', 'inventory_quantity': 20},
                    ]
                },
                {
                    'name': 'Slim Fit Jeans',
                    'slug': 'slim-fit-jeans',
                    'sku': 'VERSO-JNS-001',
                    'description': 'Modern slim fit jeans crafted from premium denim. Features a comfortable stretch fabric.',
                    'short_description': 'Premium slim fit jeans',
                    'price': 79.99,
                    'compare_at_price': 99.99,
                    'status': ProductStatus.ACTIVE,
                    'is_featured': True,
                    'inventory_quantity': 75,
                    'variants': [
                        {'size': '30', 'color': 'Blue', 'inventory_quantity': 15},
                        {'size': '32', 'color': 'Blue', 'inventory_quantity': 20},
                        {'size': '34', 'color': 'Blue', 'inventory_quantity': 15},
                        {'size': '30', 'color': 'Black', 'inventory_quantity': 10},
                        {'size': '32', 'color': 'Black', 'inventory_quantity': 15},
                    ]
                },
                {
                    'name': 'Casual Button Shirt',
                    'slug': 'casual-button-shirt',
                    'sku': 'VERSO-SHT-001',
                    'description': 'Versatile casual shirt perfect for both work and weekend. Made from breathable cotton blend.',
                    'short_description': 'Versatile casual shirt',
                    'price': 49.99,
                    'status': ProductStatus.ACTIVE,
                    'inventory_quantity': 60,
                    'variants': [
                        {'size': 'S', 'color': 'Blue', 'inventory_quantity': 15},
                        {'size': 'M', 'color': 'Blue', 'inventory_quantity': 20},
                        {'size': 'L', 'color': 'Blue', 'inventory_quantity': 15},
                        {'size': 'XL', 'color': 'Blue', 'inventory_quantity': 10},
                    ]
                },
                {
                    'name': 'Winter Wool Sweater',
                    'slug': 'winter-wool-sweater',
                    'sku': 'VERSO-SWT-001',
                    'description': 'Cozy wool sweater perfect for cold weather. Features a classic crew neck design.',
                    'short_description': 'Cozy wool sweater',
                    'price': 89.99,
                    'compare_at_price': 119.99,
                    'status': ProductStatus.ACTIVE,
                    'inventory_quantity': 40,
                    'variants': [
                        {'size': 'S', 'color': 'Gray', 'inventory_quantity': 10},
                        {'size': 'M', 'color': 'Gray', 'inventory_quantity': 15},
                        {'size': 'L', 'color': 'Gray', 'inventory_quantity': 15},
                    ]
                },
                {
                    'name': 'Leather Jacket',
                    'slug': 'leather-jacket',
                    'sku': 'VERSO-JKT-001',
                    'description': 'Premium leather jacket with a modern cut. Features multiple pockets and adjustable cuffs.',
                    'short_description': 'Premium leather jacket',
                    'price': 199.99,
                    'compare_at_price': 249.99,
                    'status': ProductStatus.ACTIVE,
                    'is_featured': True,
                    'inventory_quantity': 25,
                    'variants': [
                        {'size': 'M', 'color': 'Black', 'inventory_quantity': 8},
                        {'size': 'L', 'color': 'Black', 'inventory_quantity': 10},
                        {'size': 'XL', 'color': 'Black', 'inventory_quantity': 7},
                    ]
                }
            ]
            
            for product_data in demo_products:
                existing = Product.query.filter_by(slug=product_data['slug']).first()
                if existing:
                    continue
                
                # Extract variants data
                variants_data = product_data.pop('variants', [])
                
                # Create product
                product = Product(**product_data)
                if product.status == ProductStatus.ACTIVE:
                    product.published_at = datetime.utcnow()
                
                db.session.add(product)
                db.session.flush()  # Get product ID
                
                # Create variants
                for variant_data in variants_data:
                    variant = ProductVariant(
                        product_id=product.id,
                        **variant_data
                    )
                    db.session.add(variant)
                
                # Assign to categories (randomly)
                men_cat = Category.query.filter_by(slug='mens-clothing').first()
                if men_cat:
                    product.categories.append(men_cat)
                
                # Assign tags
                new_tag = Tag.query.filter_by(name='new-arrival').first()
                if new_tag and product.is_featured:
                    product.tags.append(new_tag)
            
            db.session.commit()
            
            # Create demo staff users
            staff_users = [
                {
                    'username': 'manager',
                    'email': 'manager@verso-store.com',
                    'full_name': 'Store Manager',
                    'role': UserRole.MANAGER,
                    'password': 'manager123',
                    'permissions': {
                        'can_create_product': True,
                        'can_edit_product': True,
                        'can_view_orders': True,
                        'can_manage_staff': False,
                        'can_refund': True,
                        'can_export_data': True
                    }
                },
                {
                    'username': 'employee',
                    'email': 'employee@verso-store.com',
                    'full_name': 'Store Employee',
                    'role': UserRole.EMPLOYEE,
                    'password': 'employee123',
                    'permissions': {
                        'can_create_product': False,
                        'can_edit_product': True,
                        'can_view_orders': True,
                        'can_manage_staff': False,
                        'can_refund': False,
                        'can_export_data': False
                    }
                }
            ]
            
            for user_data in staff_users:
                existing = User.query.filter_by(email=user_data['email']).first()
                if existing:
                    continue
                
                permissions = user_data.pop('permissions', {})
                password = user_data.pop('password')
                
                user = User(**user_data)
                user.set_password(password)
                
                # Set permissions
                for perm, value in permissions.items():
                    setattr(user, perm, value)
                
                db.session.add(user)
            
            # Create demo customers
            customers = [
                {
                    'username': 'john_doe',
                    'email': 'john.doe@example.com',
                    'full_name': 'John Doe',
                    'phone': '+1-555-0123',
                    'role': UserRole.CUSTOMER,
                    'password': 'customer123'
                },
                {
                    'username': 'jane_smith',
                    'email': 'jane.smith@example.com',
                    'full_name': 'Jane Smith',
                    'phone': '+1-555-0124',
                    'role': UserRole.CUSTOMER,
                    'password': 'customer123'
                },
                {
                    'username': 'bob_wilson',
                    'email': 'bob.wilson@example.com',
                    'full_name': 'Bob Wilson',
                    'phone': '+1-555-0125',
                    'role': UserRole.CUSTOMER,
                    'password': 'customer123'
                }
            ]
            
            customer_objects = []
            for customer_data in customers:
                existing = User.query.filter_by(email=customer_data['email']).first()
                if existing:
                    customer_objects.append(existing)
                    continue
                
                password = customer_data.pop('password')
                customer = User(**customer_data)
                customer.set_password(password)
                db.session.add(customer)
                customer_objects.append(customer)
            
            db.session.commit()
            
            # Create demo orders
            products = Product.query.limit(3).all()
            if products and customer_objects:
                for i, customer in enumerate(customer_objects[:2]):  # Only first 2 customers
                    # Create order
                    order = Order(
                        customer_id=customer.id,
                        customer_email=customer.email,
                        customer_name=customer.full_name,
                        customer_phone=customer.phone,
                        shipping_name=customer.full_name,
                        shipping_phone=customer.phone,
                        shipping_address_line1=f'{123 + i} Main Street',
                        shipping_city='New York',
                        shipping_region='NY',
                        shipping_postal_code='10001',
                        shipping_country='United States',
                        status=OrderStatus.DELIVERED if i == 0 else OrderStatus.PROCESSING,
                        payment_method=PaymentMethod.COD,
                        payment_status=PaymentStatus.PAID,
                        subtotal=0,
                        total_amount=0
                    )
                    db.session.add(order)
                    db.session.flush()
                    
                    # Add order items
                    total = 0
                    for j, product in enumerate(products[:2]):  # 2 products per order
                        variant = product.variants.first()
                        if variant:
                            quantity = j + 1
                            unit_price = variant.effective_price
                            
                            order_item = OrderItem(
                                order_id=order.id,
                                product_id=product.id,
                                product_variant_id=variant.id,
                                product_name=product.name,
                                product_sku=variant.sku or product.sku,
                                variant_size=variant.size,
                                variant_color=variant.color,
                                unit_price=unit_price,
                                quantity=quantity
                            )
                            db.session.add(order_item)
                            total += unit_price * quantity
                    
                    order.subtotal = total
                    order.total_amount = total
            
            db.session.commit()
            
            # Initialize site settings
            settings = SiteSettings.get_settings()
            settings.update_settings(
                site_name='Verso',
                site_tagline='Premium Fashion Store',
                primary_color='#000000',
                secondary_color='#6B7280',
                accent_color='#F59E0B'
            )
            
            click.echo('Demo data seeded successfully!')
            click.echo('Created:')
            click.echo(f'- {len(demo_products)} demo products')
            click.echo(f'- {len(staff_users)} staff users')
            click.echo(f'- {len(customers)} demo customers')
            click.echo('- Demo orders and site settings')
            
        except Exception as e:
            click.echo(f'Error seeding demo data: {str(e)}')
            db.session.rollback()
    
    @app.cli.command()
    @click.option('--format', default='json', type=click.Choice(['json', 'csv']), help='Export format')
    @click.option('--output-dir', default='data/exports', help='Output directory')
    def export_data(format, output_dir):
        """Export data to JSON or CSV."""
        try:
            # Create output directory
            os.makedirs(output_dir, exist_ok=True)
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            
            # Export products
            products = Product.query.all()
            products_data = []
            
            for product in products:
                product_dict = {
                    'id': product.id,
                    'name': product.name,
                    'slug': product.slug,
                    'sku': product.sku,
                    'price': float(product.price),
                    'status': product.status.value,
                    'created_at': product.created_at.isoformat(),
                    'variants': [
                        {
                            'id': v.id,
                            'size': v.size,
                            'color': v.color,
                            'inventory': v.inventory_quantity,
                            'price': float(v.price_override) if v.price_override else float(product.price)
                        }
                        for v in product.variants
                    ]
                }
                products_data.append(product_dict)
            
            # Export orders
            orders = Order.query.all()
            orders_data = []
            
            for order in orders:
                order_dict = {
                    'id': order.id,
                    'order_number': order.order_number,
                    'customer_email': order.customer_email,
                    'status': order.status.value,
                    'total_amount': float(order.total_amount),
                    'created_at': order.created_at.isoformat(),
                    'items': [
                        {
                            'product_name': item.product_name,
                            'quantity': item.quantity,
                            'unit_price': float(item.unit_price)
                        }
                        for item in order.items
                    ]
                }
                orders_data.append(order_dict)
            
            # Save files
            if format == 'json':
                # Products JSON
                products_file = os.path.join(output_dir, f'products_{timestamp}.json')
                with open(products_file, 'w') as f:
                    json.dump(products_data, f, indent=2)
                
                # Orders JSON
                orders_file = os.path.join(output_dir, f'orders_{timestamp}.json')
                with open(orders_file, 'w') as f:
                    json.dump(orders_data, f, indent=2)
                
            elif format == 'csv':
                # Products CSV
                products_file = os.path.join(output_dir, f'products_{timestamp}.csv')
                if products_data:
                    with open(products_file, 'w', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=['id', 'name', 'slug', 'sku', 'price', 'status', 'created_at'])
                        writer.writeheader()
                        for product in products_data:
                            # Flatten product data for CSV
                            csv_row = {k: v for k, v in product.items() if k != 'variants'}
                            writer.writerow(csv_row)
                
                # Orders CSV
                orders_file = os.path.join(output_dir, f'orders_{timestamp}.csv')
                if orders_data:
                    with open(orders_file, 'w', newline='') as f:
                        writer = csv.DictWriter(f, fieldnames=['id', 'order_number', 'customer_email', 'status', 'total_amount', 'created_at'])
                        writer.writeheader()
                        for order in orders_data:
                            # Flatten order data for CSV
                            csv_row = {k: v for k, v in order.items() if k != 'items'}
                            writer.writerow(csv_row)
            
            click.echo(f'Data exported successfully to {output_dir}')
            click.echo(f'Products: {len(products_data)} records')
            click.echo(f'Orders: {len(orders_data)} records')
            
        except Exception as e:
            click.echo(f'Error exporting data: {str(e)}')
    
    @app.cli.command()
    @click.argument('file_path')
    def import_data(file_path):
        """Import data from JSON file."""
        try:
            if not os.path.exists(file_path):
                click.echo(f'File not found: {file_path}')
                return
            
            with open(file_path, 'r') as f:
                data = json.load(f)
            
            # Import logic here (basic implementation)
            click.echo(f'Data import functionality would process {file_path}')
            click.echo('Note: This is a placeholder - implement full import logic as needed')
            
        except Exception as e:
            click.echo(f'Error importing data: {str(e)}')