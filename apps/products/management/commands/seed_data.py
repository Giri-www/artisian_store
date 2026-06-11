"""
Management command to seed the database with sample artisan products.
Usage: python manage.py seed_data
"""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils.text import slugify


class Command(BaseCommand):
    help = 'Seeds the database with sample categories, artisans, and products.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding database...')
        self._create_categories()
        self._create_artisans()
        self._create_products()
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))

    def _create_categories(self):
        from apps.products.models import Category
        categories = [
            {'name': 'Sarees', 'order': 1},
            {'name': 'Terracotta', 'order': 2},
            {'name': 'Handicrafts', 'order': 3},
            {'name': 'Jewellery', 'order': 4},
            {'name': 'Home Decor', 'order': 5},
            {'name': 'Handloom', 'order': 6},
        ]
        for cat_data in categories:
            slug = slugify(cat_data['name'])
            Category.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': cat_data['name'],
                    'order': cat_data['order'],
                    'is_active': True,
                    'meta_title': f'Buy {cat_data["name"]} Online | ArtisanBazaar',
                    'meta_description': f'Handcrafted {cat_data["name"].lower()} by skilled Indian artisans.',
                }
            )
        self.stdout.write(f'  Created {len(categories)} categories.')

    def _create_artisans(self):
        from apps.products.models import Artisan
        artisans = [
            {
                'name': 'Meera Devi',
                'craft_type': 'Madhubani Painting',
                'state': 'Bihar',
                'city': 'Madhubani',
                'bio': 'Meera has been practicing Madhubani painting for over 30 years, continuing a tradition passed down through generations.',
                'years_of_experience': 30,
                'is_featured': True,
            },
            {
                'name': 'Ramesh Prajapati',
                'craft_type': 'Terracotta & Pottery',
                'state': 'West Bengal',
                'city': 'Bishnupur',
                'bio': 'Ramesh comes from a long lineage of potters in Bishnupur, famous for their unique terracotta crafts.',
                'years_of_experience': 20,
                'is_featured': True,
            },
            {
                'name': 'Kavitha Nair',
                'craft_type': 'Kasavu Sarees (Kerala Handloom)',
                'state': 'Kerala',
                'city': 'Thrissur',
                'bio': 'Kavitha weaves traditional Kerala Kasavu sarees on a handloom she inherited from her grandmother.',
                'years_of_experience': 15,
                'is_featured': True,
            },
        ]
        for a in artisans:
            slug = slugify(a['name'])
            Artisan.objects.get_or_create(
                slug=slug,
                defaults={**a}
            )
        self.stdout.write(f'  Created {len(artisans)} artisans.')

    def _create_products(self):
        from apps.products.models import Category, Artisan, Product
        try:
            cat_sarees = Category.objects.get(slug='sarees')
            cat_terracotta = Category.objects.get(slug='terracotta')
            cat_handicrafts = Category.objects.get(slug='handicrafts')
            cat_handloom = Category.objects.get(slug='handloom')
        except Category.DoesNotExist:
            self.stdout.write(self.style.WARNING('  Categories not found. Run seed_data again.'))
            return

        artisan_meera = Artisan.objects.filter(slug='meera-devi').first()
        artisan_ramesh = Artisan.objects.filter(slug='ramesh-prajapati').first()
        artisan_kavitha = Artisan.objects.filter(slug='kavitha-nair').first()

        products = [
            {
                'name': 'Madhubani Painting - Tree of Life',
                'sku': 'ART-MDB-001',
                'category': cat_handicrafts,
                'artisan': artisan_meera,
                'short_description': 'Vibrant Madhubani painting on handmade paper, depicting the Tree of Life motif.',
                'description': 'This exquisite Madhubani painting is hand-drawn using natural colours on handmade paper. The Tree of Life is a recurring motif in Madhubani art, symbolising fertility and eternity.',
                'original_price': Decimal('2500.00'),
                'sale_price': Decimal('1999.00'),
                'gst_rate': Decimal('12.00'),
                'stock': 5,
                'material': 'Handmade paper, natural colours',
                'dimensions': '12 x 16 inches',
                'origin_state': 'Bihar',
                'status': 'ACTIVE',
                'is_featured': True,
                'is_new': True,
            },
            {
                'name': 'Bishnupur Terracotta Horse',
                'sku': 'ART-TRC-001',
                'category': cat_terracotta,
                'artisan': artisan_ramesh,
                'short_description': 'Traditional Bishnupur terracotta horse, hand-crafted and kiln-fired.',
                'description': 'The Bishnupur terracotta horse is an iconic folk art form from West Bengal. Each horse is hand-shaped from local clay, sun-dried, and kiln-fired.',
                'original_price': Decimal('1800.00'),
                'sale_price': Decimal('1499.00'),
                'gst_rate': Decimal('12.00'),
                'stock': 12,
                'material': 'Terracotta clay',
                'dimensions': '8 x 6 inches',
                'origin_state': 'West Bengal',
                'status': 'ACTIVE',
                'is_featured': True,
                'is_bestseller': True,
            },
            {
                'name': 'Kerala Kasavu Saree - Pure Cotton',
                'sku': 'ART-SAR-001',
                'category': cat_sarees,
                'artisan': artisan_kavitha,
                'short_description': 'Traditional Kerala Kasavu saree with gold zari border, pure cotton.',
                'description': 'The Kerala Kasavu saree is a symbol of purity and tradition. Woven on a handloom with fine cotton yarn and adorned with a rich gold zari border.',
                'original_price': Decimal('4500.00'),
                'sale_price': Decimal('3999.00'),
                'gst_rate': Decimal('5.00'),
                'stock': 8,
                'material': 'Pure cotton with gold zari',
                'dimensions': '6.3 metres (including blouse piece)',
                'origin_state': 'Kerala',
                'status': 'ACTIVE',
                'is_featured': True,
            },
            {
                'name': 'Handloom Ikat Dupatta - Indigo Blue',
                'sku': 'ART-HND-001',
                'category': cat_handloom,
                'artisan': None,
                'short_description': 'Handwoven Ikat dupatta in deep indigo blue with geometric patterns.',
                'description': 'Ikat is an ancient resist-dyeing technique where yarns are tie-dyed before weaving. This dupatta showcases geometric patterns in deep indigo blue.',
                'original_price': Decimal('1200.00'),
                'sale_price': Decimal('999.00'),
                'gst_rate': Decimal('5.00'),
                'stock': 20,
                'material': 'Handloom cotton',
                'dimensions': '2.5 metres',
                'origin_state': 'Odisha',
                'status': 'ACTIVE',
                'is_new': True,
            },
        ]

        for p_data in products:
            slug = slugify(p_data['name'])
            Product.objects.get_or_create(
                sku=p_data['sku'],
                defaults={**p_data, 'slug': slug}
            )
        self.stdout.write(f'  Created {len(products)} products.')
