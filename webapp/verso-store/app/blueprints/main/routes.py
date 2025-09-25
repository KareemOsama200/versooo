"""
Main blueprint routes.
"""
from flask import render_template, request, redirect, url_for, flash, jsonify, abort
from sqlalchemy import or_, and_, func
from app.blueprints.main import bp
from app.models.product import Product, ProductVariant, Category, Tag, ProductStatus
from app.models.contact import ContactMessage, NewsletterSubscription
from app import db

@bp.route('/')
def home():
    """Home page."""
    # Get featured products
    featured_products = Product.query.filter(
        and_(Product.status == ProductStatus.ACTIVE, Product.is_featured == True)
    ).limit(12).all()
    
    # Get new arrivals (latest 12 products)
    new_arrivals = Product.query.filter(
        Product.status == ProductStatus.ACTIVE
    ).order_by(Product.created_at.desc()).limit(12).all()
    
    # Get categories
    categories = Category.query.filter_by(is_active=True).limit(3).all()
    
    return render_template('main/home.html', 
                         featured_products=featured_products,
                         new_arrivals=new_arrivals,
                         categories=categories)

@bp.route('/shop/')
def shop():
    """Shop page with filtering."""
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    # Base query
    query = Product.query.filter(Product.status == ProductStatus.ACTIVE)
    
    # Apply filters
    size_filter = request.args.getlist('size')
    color_filter = request.args.getlist('color')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    category_filter = request.args.get('category')
    tag_filter = request.args.get('tag')
    sort_by = request.args.get('sort', 'newest')
    
    # Filter by size and color through variants
    if size_filter or color_filter:
        variant_filters = []
        if size_filter:
            variant_filters.append(ProductVariant.size.in_(size_filter))
        if color_filter:
            variant_filters.append(ProductVariant.color.in_(color_filter))
        
        if variant_filters:
            query = query.join(ProductVariant).filter(and_(*variant_filters))
    
    # Filter by price range
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    
    # Filter by category
    if category_filter:
        query = query.join(Product.categories).filter(Category.slug == category_filter)
    
    # Filter by tag
    if tag_filter:
        query = query.join(Product.tags).filter(Tag.slug == tag_filter)
    
    # Apply sorting
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_by == 'name':
        query = query.order_by(Product.name.asc())
    else:  # newest
        query = query.order_by(Product.created_at.desc())
    
    # Paginate results
    products = query.paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # Get filter options
    available_sizes = db.session.query(ProductVariant.size).distinct().filter(
        ProductVariant.size.isnot(None)
    ).all()
    available_colors = db.session.query(ProductVariant.color).distinct().filter(
        ProductVariant.color.isnot(None)
    ).all()
    categories = Category.query.filter_by(is_active=True).all()
    tags = Tag.query.all()
    
    return render_template('main/shop.html',
                         products=products,
                         available_sizes=[s[0] for s in available_sizes],
                         available_colors=[c[0] for c in available_colors],
                         categories=categories,
                         tags=tags,
                         current_filters={
                             'sizes': size_filter,
                             'colors': color_filter,
                             'min_price': min_price,
                             'max_price': max_price,
                             'category': category_filter,
                             'tag': tag_filter,
                             'sort': sort_by
                         })

@bp.route('/collections/<slug>/')
def collection(slug):
    """Collection page."""
    category = Category.query.filter_by(slug=slug, is_active=True).first_or_404()
    
    # Use the same filtering logic as shop but with category pre-selected
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    query = Product.query.filter(Product.status == ProductStatus.ACTIVE).join(
        Product.categories
    ).filter(Category.slug == slug)
    
    # Apply other filters (same as shop)
    size_filter = request.args.getlist('size')
    color_filter = request.args.getlist('color')
    min_price = request.args.get('min_price', type=float)
    max_price = request.args.get('max_price', type=float)
    sort_by = request.args.get('sort', 'newest')
    
    if size_filter or color_filter:
        variant_filters = []
        if size_filter:
            variant_filters.append(ProductVariant.size.in_(size_filter))
        if color_filter:
            variant_filters.append(ProductVariant.color.in_(color_filter))
        
        if variant_filters:
            query = query.join(ProductVariant).filter(and_(*variant_filters))
    
    if min_price is not None:
        query = query.filter(Product.price >= min_price)
    if max_price is not None:
        query = query.filter(Product.price <= max_price)
    
    if sort_by == 'price_asc':
        query = query.order_by(Product.price.asc())
    elif sort_by == 'price_desc':
        query = query.order_by(Product.price.desc())
    elif sort_by == 'name':
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())
    
    products = query.paginate(page=page, per_page=per_page, error_out=False)
    
    # Get filter options
    available_sizes = db.session.query(ProductVariant.size).distinct().filter(
        ProductVariant.size.isnot(None)
    ).all()
    available_colors = db.session.query(ProductVariant.color).distinct().filter(
        ProductVariant.color.isnot(None)
    ).all()
    
    return render_template('main/collection.html',
                         category=category,
                         products=products,
                         available_sizes=[s[0] for s in available_sizes],
                         available_colors=[c[0] for c in available_colors])

@bp.route('/product/<slug>/')
def product_detail(slug):
    """Product detail page."""
    product = Product.query.filter_by(slug=slug, status=ProductStatus.ACTIVE).first_or_404()
    
    # Get related products (same category)
    related_products = []
    if product.categories:
        related_products = Product.query.filter(
            and_(
                Product.status == ProductStatus.ACTIVE,
                Product.id != product.id,
                Product.categories.any(Category.id.in_([c.id for c in product.categories]))
            )
        ).limit(4).all()
    
    return render_template('main/product_detail.html',
                         product=product,
                         related_products=related_products)

@bp.route('/search')
def search():
    """Search products."""
    query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    if not query:
        return redirect(url_for('main.shop'))
    
    # Search in product name and description
    products = Product.query.filter(
        and_(
            Product.status == ProductStatus.ACTIVE,
            or_(
                Product.name.ilike(f'%{query}%'),
                Product.description.ilike(f'%{query}%'),
                Product.short_description.ilike(f'%{query}%')
            )
        )
    ).paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('main/search.html',
                         products=products,
                         query=query)

@bp.route('/about')
def about():
    """About page."""
    return render_template('main/about.html')

@bp.route('/contact', methods=['GET', 'POST'])
def contact():
    """Contact page."""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        subject = request.form.get('subject')
        message = request.form.get('message')
        
        if not all([name, email, subject, message]):
            flash('Please fill in all required fields.', 'error')
            return render_template('main/contact.html')
        
        # Save contact message
        contact_message = ContactMessage(
            name=name,
            email=email,
            phone=phone,
            subject=subject,
            message=message
        )
        db.session.add(contact_message)
        db.session.commit()
        
        flash('Thank you for your message! We\'ll get back to you soon.', 'success')
        return redirect(url_for('main.contact'))
    
    return render_template('main/contact.html')

@bp.route('/terms')
def terms():
    """Terms of service page."""
    return render_template('main/terms.html')

@bp.route('/privacy')
def privacy():
    """Privacy policy page."""
    return render_template('main/privacy.html')

@bp.route('/newsletter/subscribe', methods=['POST'])
def newsletter_subscribe():
    """Subscribe to newsletter."""
    email = request.form.get('email')
    
    if not email:
        flash('Please enter a valid email address.', 'error')
        return redirect(request.referrer or url_for('main.home'))
    
    try:
        NewsletterSubscription.subscribe(email, source='footer')
        flash('Successfully subscribed to our newsletter!', 'success')
    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
    
    return redirect(request.referrer or url_for('main.home'))

# AJAX endpoints for autocomplete
@bp.route('/api/search/autocomplete')
def search_autocomplete():
    """Autocomplete search suggestions."""
    query = request.args.get('q', '').strip()
    
    if len(query) < 2:
        return jsonify([])
    
    # Search product names
    products = Product.query.filter(
        and_(
            Product.status == ProductStatus.ACTIVE,
            Product.name.ilike(f'%{query}%')
        )
    ).limit(5).all()
    
    suggestions = [{'name': p.name, 'url': url_for('main.product_detail', slug=p.slug)} 
                  for p in products]
    
    return jsonify(suggestions)