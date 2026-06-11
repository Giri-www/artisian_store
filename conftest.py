"""
Global pytest fixtures.
"""
import pytest


@pytest.fixture
def user(db):
    from apps.accounts.models import User
    return User.objects.create_user(
        username='testuser', phone='9876543210', password='testpass123',
        first_name='Test', last_name='User', is_verified=True
    )


@pytest.fixture
def admin_user(db):
    from apps.accounts.models import User
    return User.objects.create_superuser(
        username='admin', email='admin@test.com', password='adminpass123'
    )


@pytest.fixture
def category(db):
    from apps.products.models import Category
    return Category.objects.create(name='Handicrafts', slug='handicrafts', is_active=True)


@pytest.fixture
def artisan(db):
    from apps.products.models import Artisan
    return Artisan.objects.create(
        name='Test Artisan', slug='test-artisan',
        bio='A skilled artisan.', state='West Bengal', city='Kolkata',
        craft_type='Pottery'
    )


@pytest.fixture
def product(db, category, artisan):
    from decimal import Decimal
    from apps.products.models import Product
    return Product.objects.create(
        name='Test Product', slug='test-product', sku='TEST-001',
        category=category, artisan=artisan,
        short_description='A test product.',
        description='Full description of the test product.',
        original_price=Decimal('1000.00'),
        sale_price=Decimal('799.00'),
        gst_rate=Decimal('12.00'),
        stock=10, status='ACTIVE',
        weight_grams=500,
    )


@pytest.fixture
def coupon(db):
    from decimal import Decimal
    from django.utils import timezone
    from datetime import timedelta
    from apps.orders.models import Coupon
    return Coupon.objects.create(
        code='SAVE10',
        discount_type='PERCENT',
        value=Decimal('10.00'),
        min_order_value=Decimal('500.00'),
        max_discount=Decimal('200.00'),
        valid_from=timezone.now() - timedelta(days=1),
        valid_until=timezone.now() + timedelta(days=30),
        is_active=True,
    )


@pytest.fixture
def client_with_user(client, user):
    client.force_login(user)
    return client
