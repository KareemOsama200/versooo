# Verso — Full E-commerce Clothing Store (Flask)

A complete, production-ready e-commerce clothing website built with Flask, designed for easy deployment to PythonAnywhere and other hosting platforms.

![Verso Demo](https://via.placeholder.com/800x400/ff4d6d/ffffff?text=Verso+E-commerce+Store)

## 🌟 Features

### Customer Features
- **Modern Responsive Design**: Mobile-first design with Tailwind CSS
- **Product Browsing**: Advanced filtering and search functionality
- **Shopping Cart**: Persistent cart with real-time updates
- **User Authentication**: Registration, login, profile management
- **Secure Checkout**: Multi-step checkout with address validation
- **Order Tracking**: Complete order history and status updates
- **Wishlist**: Save favorite products for later

### Admin Features
- **Admin Dashboard**: Comprehensive analytics and KPIs
- **Product Management**: Full CRUD operations for products and variants
- **Order Management**: Order processing and status updates
- **User Management**: Staff and customer management with role-based permissions
- **Media Management**: File upload and organization system
- **Site Settings**: Customizable site configuration
- **Data Export**: CSV and JSON export capabilities

### Technical Features
- **Role-Based Access Control**: Admin, Manager, Employee, Customer roles
- **API Endpoints**: RESTful API for AJAX operations
- **Database Migrations**: Alembic-powered schema management
- **CLI Commands**: Administrative commands for setup and maintenance
- **Security Features**: CSRF protection, password hashing, input validation
- **Audit Logging**: Staff action tracking and audit trails

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)
- Git (for cloning the repository)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd verso-store
   ```

2. **Create and activate virtual environment**
   ```bash
   python3 -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` file with your configuration (see Configuration section)

5. **Initialize the database**
   ```bash
   flask db upgrade
   ```

6. **Create admin user**
   ```bash
   flask create-admin
   ```
   Default credentials: `admin@verso-store.com` / `admin123`

7. **Seed demo data (optional)**
   ```bash
   flask seed-demo-data
   ```

8. **Run the development server**
   ```bash
   flask run
   ```
   Visit `http://localhost:5000`

## 📋 Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure the following:

```bash
# Flask Configuration
SECRET_KEY=your-secret-key-here
FLASK_ENV=development
FLASK_APP=app.py

# Database Configuration
DATABASE_URL=sqlite:///verso.db

# Email Configuration (optional)
MAIL_SERVER=localhost
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@example.com
MAIL_PASSWORD=your-email-password
MAIL_DEFAULT_SENDER=noreply@verso-store.com

# Stripe Configuration (optional)
STRIPE_PUBLISHABLE_KEY=pk_test_your_key_here
STRIPE_SECRET_KEY=sk_test_your_key_here

# Site Configuration
SITE_NAME=Verso
SITE_URL=http://localhost:5000
NEW_PRODUCT_DAYS=30
LOW_STOCK_THRESHOLD=10

# Security
WTF_CSRF_ENABLED=True
```

### Database Configuration

By default, Verso uses SQLite for development. For production, you can use PostgreSQL:

```bash
# PostgreSQL
DATABASE_URL=postgresql://username:password@localhost/verso_db

# MySQL
DATABASE_URL=mysql://username:password@localhost/verso_db
```

## 🌐 PythonAnywhere Deployment

Follow these steps to deploy Verso on PythonAnywhere:

### Step 1: Create PythonAnywhere Account

1. Sign up at [PythonAnywhere](https://www.pythonanywhere.com/)
2. Choose a plan (free tier available for testing)

### Step 2: Upload Code

Option A: **Git Clone** (Recommended)
```bash
# In PythonAnywhere Bash console
git clone <your-repository-url> verso-store
cd verso-store
```

Option B: **File Upload**
1. Download the project as ZIP
2. Upload via PythonAnywhere Files tab
3. Extract in your home directory

### Step 3: Create Virtual Environment

```bash
# In PythonAnywhere Bash console
cd ~/verso-store
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

1. Go to PythonAnywhere Web tab
2. Click on your web app
3. Scroll to "Environment variables" section
4. Add the following variables:

```
SECRET_KEY=your-production-secret-key-here
FLASK_ENV=production
DATABASE_URL=sqlite:////home/yourusername/verso-store/verso.db
MAIL_SERVER=your-smtp-server
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@example.com
MAIL_PASSWORD=your-email-password
SITE_URL=https://yourusername.pythonanywhere.com
```

### Step 5: Database Setup

```bash
# In PythonAnywhere Bash console
cd ~/verso-store
source venv/bin/activate
export FLASK_APP=app.py

# Run migrations
flask db upgrade

# Create admin user
flask create-admin --username admin --password your-secure-password --email admin@yourstore.com

# Seed demo data (optional)
flask seed-demo-data
```

### Step 6: Configure Static Files

In PythonAnywhere Web tab:

1. **Static files mapping**:
   - URL: `/static/`
   - Directory: `/home/yourusername/verso-store/app/static/`

2. **Media files mapping**:
   - URL: `/media/`
   - Directory: `/home/yourusername/verso-store/media/`

### Step 7: Configure WSGI File

Replace the content of your WSGI file (`/var/www/yourusername_pythonanywhere_com_wsgi.py`):

```python
import sys
import os

# Add your project directory to sys.path
project_home = '/home/yourusername/verso-store'
if project_home not in sys.path:
    sys.path.insert(0, project_home)

# Activate virtual environment
activate_this = '/home/yourusername/verso-store/venv/bin/activate_this.py'
with open(activate_this) as f:
    exec(f.read(), {'__file__': activate_this})

# Import Flask application
from app import create_app
application = create_app()
```

### Step 8: Restart Web App

1. Go to PythonAnywhere Web tab
2. Click "Reload" button
3. Visit your site at `https://yourusername.pythonanywhere.com`

### Step 9: Verify Deployment

1. **Test homepage**: Should load with demo products
2. **Test admin login**: Login at `/auth/login` with admin credentials
3. **Test admin dashboard**: Should show KPIs and recent orders
4. **Test static files**: Images and CSS should load correctly

## 🧪 Testing

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-flask

# Run all tests
pytest

# Run with coverage
pytest --cov=app tests/

# Run specific test file
pytest tests/test_auth.py
```

### Test Coverage

The test suite covers:
- User authentication and authorization
- Product management
- Shopping cart operations
- Order processing
- Admin permissions
- API endpoints

### Writing Tests

Tests are located in the `tests/` directory. Example test structure:

```python
def test_user_registration(client):
    """Test user registration process."""
    response = client.post('/auth/register', data={
        'full_name': 'Test User',
        'email': 'test@example.com',
        'password': 'testpass123',
        'confirm_password': 'testpass123',
        'accept_terms': True
    })
    assert response.status_code == 302  # Redirect after successful registration
```

## 🛠️ Management Commands

Verso includes several CLI commands for administration:

### User Management
```bash
# Create admin user
flask create-admin --username admin --password admin123 --email admin@store.com

# Create admin with custom details
flask create-admin --username superuser --password securepass --email admin@mystore.com --name "Store Administrator"
```

### Data Management
```bash
# Seed demo data (products, users, orders)
flask seed-demo-data

# Export data to CSV
flask export-data --format csv --output-dir data/exports

# Export data to JSON
flask export-data --format json --output-dir data/exports

# Import data from JSON
flask import-data data/imports/products.json
```

### Database Operations
```bash
# Create migration
flask db migrate -m "Description of changes"

# Apply migrations
flask db upgrade

# Show current migration
flask db current

# Show migration history
flask db history
```

## 📁 Project Structure

```
verso-store/
├── app/                          # Main application package
│   ├── __init__.py              # Application factory
│   ├── models/                  # Database models
│   │   ├── user.py             # User and authentication models
│   │   ├── product.py          # Product and variant models
│   │   ├── cart.py             # Shopping cart models
│   │   ├── order.py            # Order and order item models
│   │   ├── settings.py         # Site settings model
│   │   ├── contact.py          # Contact and newsletter models
│   │   └── audit.py            # Audit logging models
│   ├── blueprints/             # Application blueprints
│   │   ├── main/               # Main public routes
│   │   ├── auth/               # Authentication routes
│   │   ├── admin/              # Admin dashboard routes
│   │   ├── cart/               # Shopping cart routes
│   │   ├── checkout/           # Checkout process routes
│   │   └── api/                # API endpoints
│   ├── templates/              # Jinja2 templates
│   │   ├── base.html           # Base template
│   │   ├── main/               # Public page templates
│   │   ├── auth/               # Authentication templates
│   │   ├── admin/              # Admin dashboard templates
│   │   ├── cart/               # Cart templates
│   │   ├── checkout/           # Checkout templates
│   │   └── errors/             # Error page templates
│   ├── static/                 # Static files
│   │   ├── css/                # Stylesheets
│   │   ├── js/                 # JavaScript files
│   │   └── images/             # Static images
│   └── cli.py                  # CLI commands
├── migrations/                  # Database migrations
├── media/                      # User uploaded media
│   └── products/               # Product images and videos
├── data/                       # Data exports and backups
│   ├── customers/              # Customer data exports
│   ├── orders/                 # Order data exports
│   ├── products/               # Product data exports
│   └── exports/                # General exports
├── tests/                      # Test suite
├── instance/                   # Instance-specific files
├── requirements.txt            # Python dependencies
├── .env.example               # Environment variables template
├── .gitignore                 # Git ignore rules
└── app.py                     # Application entry point
```

## 🎨 Customization

### Styling

Verso uses Tailwind CSS for styling with a custom color scheme inspired by modern e-commerce sites:

- **Primary Color**: `#0f1724` (Dark navy)
- **Accent Color**: `#ff4d6d` (Coral pink)
- **Gold Accent**: `#f5a623` (Warm gold)

To customize colors, modify the Tailwind configuration in `templates/base.html`:

```javascript
tailwind.config = {
    theme: {
        extend: {
            colors: {
                primary: '#your-primary-color',
                accent: '#your-accent-color',
                gold: '#your-gold-color',
            }
        }
    }
}
```

### Site Settings

Configure site-wide settings through the admin dashboard:

1. Login as admin
2. Go to Admin Dashboard → Settings
3. Modify:
   - Site name and tagline
   - Theme colors
   - Product display settings
   - Email settings
   - Business information

### Adding New Features

To extend Verso with new features:

1. **Create new models** in `app/models/`
2. **Add database migrations** with `flask db migrate`
3. **Create new routes** in appropriate blueprints
4. **Add templates** in `app/templates/`
5. **Update admin interface** if needed

## 🔒 Security Features

### Authentication & Authorization
- Secure password hashing with Werkzeug
- Session-based authentication with Flask-Login
- Role-based access control (RBAC)
- CSRF protection on all forms

### Data Protection
- Input validation and sanitization
- SQL injection prevention through ORM
- File upload validation and restrictions
- Secure file storage practices

### Production Security Checklist

Before deploying to production:

- [ ] Change default admin credentials
- [ ] Set strong `SECRET_KEY` in environment variables
- [ ] Enable HTTPS/SSL
- [ ] Configure proper file permissions
- [ ] Set up database backups
- [ ] Enable logging and monitoring
- [ ] Review and update dependencies
- [ ] Configure proper error handling

## 🐛 Troubleshooting

### Common Issues

**1. Database Migration Errors**
```bash
# Reset migrations (development only)
rm -rf migrations/
flask db init
flask db migrate -m "Initial migration"
flask db upgrade
```

**2. Static Files Not Loading**
- Check file permissions
- Verify static file mappings in web server config
- Clear browser cache

**3. Permission Denied Errors**
```bash
# Fix file permissions (Linux/macOS)
chmod -R 755 app/static/
chmod -R 755 media/
```

**4. Email Configuration Issues**
- Verify SMTP settings in environment variables
- Check firewall settings for SMTP ports
- Test with console email backend for development

**5. Import/Module Errors**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### Getting Help

1. Check the [Issues](link-to-issues) page for known problems
2. Review server logs for error details
3. Verify configuration against this documentation
4. Check Flask and extension documentation

## 📊 Performance Optimization

### Database Optimization
- Index frequently queried fields
- Use database connection pooling
- Implement query result caching
- Regular database maintenance

### Caching Strategies
```python
# Example Redis caching setup
from flask_caching import Cache

cache = Cache()
cache.init_app(app, config={'CACHE_TYPE': 'redis'})

@cache.memoize(timeout=300)
def get_featured_products():
    return Product.query.filter_by(is_featured=True).all()
```

### File Optimization
- Compress images before upload
- Use CDN for static file delivery
- Enable gzip compression
- Implement browser caching headers

## 🚀 Scaling Considerations

### Horizontal Scaling
- Implement session storage in Redis/database
- Use load balancer for multiple app instances
- Separate media storage (AWS S3, CloudFlare)
- Database read replicas for queries

### Monitoring & Analytics
- Implement application monitoring (Sentry)
- Set up performance monitoring
- Add Google Analytics or similar
- Monitor database performance

## 📝 API Documentation

### Authentication Required Endpoints

All admin API endpoints require authentication and appropriate permissions.

**Add to Cart**
```http
POST /api/cart/add
Content-Type: application/json

{
    "variant_id": 1,
    "quantity": 2
}
```

**Update Cart**
```http
POST /api/cart/update
Content-Type: application/json

{
    "variant_id": 1,
    "quantity": 3
}
```

**Product Search**
```http
GET /api/products?q=shirt&category=mens-clothing&limit=10
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Write tests for new features
- Update documentation as needed
- Use meaningful commit messages

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [Flask](https://flask.palletsprojects.com/) - The web framework used
- [Tailwind CSS](https://tailwindcss.com/) - For the styling system
- [SQLAlchemy](https://www.sqlalchemy.org/) - Database ORM
- [PythonAnywhere](https://www.pythonanywhere.com/) - Hosting platform

## 📞 Support

- **Documentation**: This README and inline code comments
- **Issues**: Use the GitHub Issues page for bug reports
- **Email**: Contact support for deployment assistance

---

Built with ❤️ by the Verso team. Happy selling! 🛍️