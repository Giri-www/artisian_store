"""
Management command to seed the database with rich artisan marketplace data.
Usage: python manage.py seed_data [--flush]

Covers all 11 product categories:
  Terracotta, Bankura Horses, Pottery, Sarees, Handloom, Jewellery,
  Home Decor, Bamboo Crafts, Wooden Crafts, Eco-Friendly, Gift Items
"""
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.utils.text import slugify


CATEGORIES = [
    {'name': 'Terracotta',        'order': 1,  'description': 'Handcrafted terracotta figurines, pots, and decor from Bengal and Rajasthan.'},
    {'name': 'Bankura Horses',    'order': 2,  'description': 'Iconic geometric clay horses from Bankura, West Bengal — a GI-tagged craft.'},
    {'name': 'Pottery',           'order': 3,  'description': 'Wheel-thrown and hand-built earthenware pottery from Khurja, Jaipur, and Manipur.'},
    {'name': 'Sarees',            'order': 4,  'description': 'Handloom and handcrafted sarees — Banarasi, Kanjeevaram, Madhubani, and more.'},
    {'name': 'Handloom',          'order': 5,  'description': 'Traditional handwoven fabrics, dupattas, and stoles from across India.'},
    {'name': 'Jewellery',         'order': 6,  'description': 'Handmade silver, brass, terracotta, and beaded jewellery by Indian artisans.'},
    {'name': 'Home Decor',        'order': 7,  'description': 'Artisan-made home decor — lamps, wall art, cushions, and table accents.'},
    {'name': 'Bamboo Crafts',     'order': 8,  'description': 'Sustainable bamboo products — baskets, furniture, kitchenware, and decor.'},
    {'name': 'Wooden Crafts',     'order': 9,  'description': 'Hand-carved wooden toys, boxes, sculptures, and furniture.'},
    {'name': 'Eco-Friendly',      'order': 10, 'description': 'Sustainable, zero-waste artisan products — jute, coir, recycled cotton, and natural materials.'},
    {'name': 'Gift Items',        'order': 11, 'description': 'Curated artisan gift hampers, diyas, festive sets, and personalised keepsakes.'},
]

ARTISANS = [
    {
        'name': 'Ramesh Prajapati',
        'craft_type': 'Terracotta & Pottery',
        'state': 'West Bengal',
        'city': 'Bishnupur',
        'bio': 'Third-generation potter from the terracotta belt of Bishnupur. Ramesh combines ancient Bankura clay traditions with contemporary forms, each piece kiln-fired in a wood-burning oven.',
        'years_of_experience': 25,
        'is_featured': True,
        'is_verified': True,
        'awards': 'West Bengal State Handicrafts Award (2018) · Featured in Crafts of Bengal Exhibition, Kolkata',
    },
    {
        'name': 'Meera Devi',
        'craft_type': 'Madhubani Painting & Textiles',
        'state': 'Bihar',
        'city': 'Madhubani',
        'bio': 'National award-winning Madhubani artist who has been practising the art for 30+ years. Meera weaves mythological motifs from the Ramayana into vibrant hand-painted fabrics and canvases.',
        'years_of_experience': 30,
        'is_featured': True,
        'is_verified': True,
        'awards': 'National Award for Master Craftsman (2015) · Padma Shri nominee 2022 · Featured at India International Trade Fair',
    },
    {
        'name': 'Kavitha Nair',
        'craft_type': 'Kerala Handloom & Kasavu Weaving',
        'state': 'Kerala',
        'city': 'Thrissur',
        'bio': 'Kavitha inherited her grandmother\'s handloom in the weaving town of Thrissur. She produces exquisite Kasavu sarees using 100% organic cotton with traditional gold zari borders.',
        'years_of_experience': 18,
        'is_featured': True,
        'is_verified': True,
        'awards': 'Kerala State Handloom Development Corporation Award (2020) · GI Tag certified Kasavu weaver',
    },
    {
        'name': 'Suresh Agarwal',
        'craft_type': 'Wooden Toys & Lacquerware',
        'state': 'Karnataka',
        'city': 'Channapatna',
        'bio': 'From Channapatna — the Toy Town of India — Suresh hand-turns wooden toys and figures using ivory wood and natural vegetable dyes in the 200-year-old Channapatna tradition.',
        'years_of_experience': 22,
        'is_featured': True,
        'is_verified': True,
        'awards': 'Karnataka Rajyotsava Award (2019) · Channapatna GI-certified craftsman · Best Handicraft Export Award 2021',
    },
    {
        'name': 'Lakshmi Bai',
        'craft_type': 'Silver & Tribal Jewellery',
        'state': 'Odisha',
        'city': 'Cuttack',
        'bio': 'Master of Cuttack\'s famous Tarakasi (silver filigree) craft, a 500-year-old tradition. Each piece requires weeks of delicate hand-work with fine silver wire.',
        'years_of_experience': 28,
        'is_featured': True,
        'is_verified': True,
        'awards': 'National Award for Tarakasi Filigree (2013) · Odisha Living Heritage Award · Work displayed at Victoria & Albert Museum, London',
    },
    {
        'name': 'Arjun Mahato',
        'craft_type': 'Bamboo & Cane Weaving',
        'state': 'Jharkhand',
        'city': 'Ranchi',
        'bio': 'Arjun learnt bamboo weaving from his tribal community in the Santhal Parganas. His eco-friendly baskets, lamps, and furniture pieces blend tribal patterns with modern utility.',
        'years_of_experience': 15,
        'is_featured': False,
        'is_verified': True,
        'awards': 'Jharkhand Tribal Craft Award (2021)',
    },
    {
        'name': 'Fatima Bibi',
        'craft_type': 'Banarasi Silk Weaving',
        'state': 'Uttar Pradesh',
        'city': 'Varanasi',
        'bio': 'A sixth-generation weaver from Varanasi. Fatima\'s Banarasi silk sarees feature intricate brocade work using pure gold and silver zari threads on a Jacquard handloom.',
        'years_of_experience': 35,
        'is_featured': True,
        'is_verified': True,
        'awards': 'Uttar Pradesh Shilp Guru Award (2016) · Banarasi Silk GI-certified weaver · National Minority Award 2019',
    },
    {
        'name': 'Gopal Vishwakarma',
        'craft_type': 'Brass & Dhokra Metal Casting',
        'state': 'Chhattisgarh',
        'city': 'Kondagaon',
        'bio': 'Gopal practises the 4,000-year-old Dhokra lost-wax casting technique. His brass figurines, tribal diyas, and decorative pieces are displayed in museums across the world.',
        'years_of_experience': 20,
        'is_featured': False,
        'is_verified': False,
        'awards': '',
    },
    {
        'name': 'Shanti Devi',
        'craft_type': 'Jute & Natural Fibre Crafts',
        'state': 'West Bengal',
        'city': 'Murshidabad',
        'bio': 'A pioneer of eco-friendly jute craft, Shanti leads a self-help group of 50 women artisans who produce sustainable bags, decor, and home textiles from locally grown jute.',
        'years_of_experience': 12,
        'is_featured': False,
        'is_verified': False,
        'awards': '',
    },
    {
        'name': 'Mohan Lal Kumhar',
        'craft_type': 'Blue Pottery (Jaipur)',
        'state': 'Rajasthan',
        'city': 'Jaipur',
        'bio': 'Jaipur\'s famous blue pottery uses quartz stone powder and no clay. Mohan is one of the last master craftsmen who knows the original Persian-influenced recipe.',
        'years_of_experience': 32,
        'is_featured': True,
        'is_verified': True,
        'awards': 'National Award for Blue Pottery (2010) · Rajasthan Gaurav Puraskar · GI-tagged Jaipur Blue Pottery master',
    },
]


PRODUCTS = [
    # ─── TERRACOTTA ────────────────────────────────────────────────────────
    {
        'name': 'Bankura Terracotta Vase – Large',
        'cat': 'terracotta', 'artisan': 'ramesh-prajapati', 'sku': 'TRC-001',
        'short_description': 'Hand-shaped kiln-fired terracotta vase with traditional geometric etchings from Bishnupur.',
        'description': 'Crafted from the red alluvial clay of Bishnupur, this large terracotta vase is shaped on a potter\'s wheel and decorated with geometric patterns inspired by the Bankura temple carvings. Sun-dried for 5 days before kiln-firing.',
        'story': 'The etching patterns come from the 17th-century Rasmancha temple at Bishnupur.',
        'care_instructions': 'Wipe with a dry cloth. Do not submerge in water. Occasional oiling preserves colour.',
        'original_price': '2200.00', 'sale_price': '1799.00', 'gst_rate': '12.00',
        'stock': 15, 'material': 'Terracotta clay', 'dimensions': '12 x 8 inches',
        'origin_state': 'West Bengal', 'colour': 'Terracotta red',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '6914', 'weight_grams': 800,
    },
    {
        'name': 'Terracotta Tribal Wall Plate',
        'cat': 'terracotta', 'artisan': 'ramesh-prajapati', 'sku': 'TRC-002',
        'short_description': 'Decorative terracotta wall plate with Santali tribal motifs — dancing figures, elephants, and peacocks.',
        'description': 'This round wall plate is hand-pressed from local clay and etched with Santali tribal motifs. Fired at high temperature, then finished with a natural oxide wash.',
        'story': 'Inspired by the festival paintings of the Santal tribes of Bengal.',
        'care_instructions': 'Wall-mount only. Dust with a dry brush.',
        'original_price': '1500.00', 'sale_price': '1299.00', 'gst_rate': '12.00',
        'stock': 20, 'material': 'Terracotta with oxide wash', 'dimensions': '10 inches diameter',
        'origin_state': 'West Bengal', 'colour': 'Earthy brown',
        'is_featured': False, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '6914', 'weight_grams': 400,
    },
    {
        'name': 'Hand-Painted Terracotta Diyas – Set of 3',
        'cat': 'terracotta', 'artisan': 'ramesh-prajapati', 'sku': 'TRC-003',
        'short_description': 'Hand-painted terracotta diyas with multicolour floral motifs — perfect for Diwali and daily puja.',
        'description': 'A set of three terracotta diyas, each hand-painted in a unique floral design using mineral colours. Kiln-fired for strength. Ideal for Diwali, everyday puja, or as a decorative accent.',
        'story': 'Every Diwali, Ramesh donates 100 diyas to the local temple.',
        'care_instructions': 'Soak wick in oil for 30 minutes before first use. Never leave burning unattended.',
        'original_price': '499.00', 'sale_price': '399.00', 'gst_rate': '12.00',
        'stock': 80, 'material': 'Terracotta with mineral colours', 'dimensions': '3 inches diameter each',
        'origin_state': 'West Bengal', 'colour': 'Multicolour',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '6914', 'weight_grams': 300,
    },

    # ─── BANKURA HORSES ────────────────────────────────────────────────────
    {
        'name': 'Bankura Horse – Classic 8 Inch',
        'cat': 'bankura-horses', 'artisan': 'ramesh-prajapati', 'sku': 'BKH-001',
        'short_description': 'The iconic GI-tagged Bankura terracotta horse — a symbol of West Bengal folk art heritage.',
        'description': 'The Bankura horse originates from Panchmura village in Bankura district. Characterised by its elongated neck, upturned nose, and geometric body. Hand-shaped, sun-dried, kiln-fired, and finished with a terracotta polish.',
        'story': 'The Bankura horse was once used in tribal rituals. It appeared on the 2-rupee postal stamp.',
        'care_instructions': 'Dust with a soft dry cloth. Keep away from moisture.',
        'original_price': '1800.00', 'sale_price': '1499.00', 'gst_rate': '12.00',
        'stock': 25, 'material': 'Terracotta clay', 'dimensions': '8 x 5 x 3 inches',
        'origin_state': 'West Bengal', 'colour': 'Terracotta',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '6913', 'weight_grams': 450,
    },
    {
        'name': 'Bankura Horse Pair – Large 12 Inch',
        'cat': 'bankura-horses', 'artisan': 'ramesh-prajapati', 'sku': 'BKH-002',
        'short_description': 'A pair of large 12-inch Bankura horses — a stunning centrepiece or premium wedding gift.',
        'description': 'Two large 12-inch Bankura horses, hand-crafted from finest Panchmura clay, kiln-fired at 900C, and finished with a traditional ochre polish. Gifting a pair is considered auspicious — they symbolise strength, beauty, and prosperity.',
        'story': 'These horses are made from the same clay deposit that Ramesh\'s grandfather used 50 years ago.',
        'care_instructions': 'Dust with a soft cloth. Suitable for indoor display only.',
        'original_price': '4500.00', 'sale_price': '3799.00', 'gst_rate': '12.00',
        'stock': 8, 'material': 'Panchmura terracotta clay', 'dimensions': '12 x 7 x 4 inches each',
        'origin_state': 'West Bengal', 'colour': 'Terracotta ochre',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '6913', 'weight_grams': 1200,
    },

    # ─── POTTERY ──────────────────────────────────────────────────────────
    {
        'name': 'Jaipur Blue Pottery Bowl – Turquoise Floral',
        'cat': 'pottery', 'artisan': 'mohan-lal-kumhar', 'sku': 'POT-001',
        'short_description': 'Authentic Jaipur blue pottery bowl with turquoise floral motifs — quartz-based, lead-free glaze.',
        'description': 'Jaipur blue pottery is made without clay — the dough uses quartz stone powder, glass, and Multani Mitti. Mohan shapes this bowl on a stone surface, then hand-paints turquoise floral motifs before low-temperature firing.',
        'story': 'This 500-year-old Persian-influenced craft was revived by Mohan\'s grandfather in the 1960s.',
        'care_instructions': 'Hand-wash only. Do not microwave. Decorative — not food-safe.',
        'original_price': '2200.00', 'sale_price': '1899.00', 'gst_rate': '12.00',
        'stock': 12, 'material': 'Quartz powder, glass, Multani Mitti', 'dimensions': '8 inches diameter',
        'origin_state': 'Rajasthan', 'colour': 'Turquoise and white',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '6911', 'weight_grams': 350,
    },
    {
        'name': 'Khurja Pottery Mugs – Set of 4',
        'cat': 'pottery', 'artisan': 'ramesh-prajapati', 'sku': 'POT-002',
        'short_description': 'Wheel-thrown Khurja stoneware mugs with hand-painted cobalt blue pattern — microwave safe.',
        'description': 'These stoneware mugs are wheel-thrown, bisque-fired, hand-painted with a classic cobalt blue pattern, then glaze-fired at 1250C. Each mug holds 300ml and is microwave and dishwasher safe.',
        'story': 'Khurja pottery traditions were brought to India by Persian artisans in the 14th century.',
        'care_instructions': 'Microwave and dishwasher safe. Avoid soaking for long periods.',
        'original_price': '1800.00', 'sale_price': '1499.00', 'gst_rate': '12.00',
        'stock': 30, 'material': 'Stoneware clay, cobalt glaze', 'dimensions': '9 cm tall, 300ml',
        'origin_state': 'Uttar Pradesh', 'colour': 'Cobalt blue and white',
        'is_featured': False, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '6911', 'weight_grams': 700,
    },

    # ─── SAREES ───────────────────────────────────────────────────────────
    {
        'name': 'Banarasi Katan Silk Saree – Deep Red',
        'cat': 'sarees', 'artisan': 'fatima-bibi', 'sku': 'SAR-001',
        'short_description': 'Handwoven Banarasi Katan silk saree with pure gold zari brocade — a bridal heirloom.',
        'description': 'Woven on a handloom over 15-20 days, this Banarasi Katan silk saree features intricate gold zari brocade on a deep crimson ground. The pallu depicts the traditional Butidar motif. Pure zari content confirmed, GI-tagged product.',
        'story': 'Fatima\'s family has woven on the same looms in the old city of Varanasi for six generations.',
        'care_instructions': 'Dry clean only. Store in muslin cloth. Keep away from moisture and direct sunlight.',
        'original_price': '18500.00', 'sale_price': '15999.00', 'gst_rate': '5.00',
        'stock': 3, 'material': 'Pure Katan silk with gold zari',
        'dimensions': '6.3 metres (5.5m + 0.8m blouse)', 'origin_state': 'Uttar Pradesh',
        'colour': 'Deep red with gold',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '5007', 'weight_grams': 700,
    },
    {
        'name': 'Kerala Kasavu Saree – Cotton, Cream and Gold',
        'cat': 'sarees', 'artisan': 'kavitha-nair', 'sku': 'SAR-002',
        'short_description': 'Traditional Kerala Kasavu handloom saree with gold zari border on pure cotton.',
        'description': 'Woven on a handloom with 80-count cotton yarn, this Kasavu saree features a 3-inch gold zari border and simple gold pallu. Traditionally worn at Onam, Vishu, and weddings.',
        'story': 'Kavitha learned to weave at age 9. The zari border is woven simultaneously — not embroidered on afterwards.',
        'care_instructions': 'First wash: soak in cold water with a pinch of salt for 20 minutes. Dry in shade.',
        'original_price': '4500.00', 'sale_price': '3999.00', 'gst_rate': '5.00',
        'stock': 10, 'material': 'Pure 80-count cotton with gold zari',
        'dimensions': '6.3 metres', 'origin_state': 'Kerala',
        'colour': 'Off-white with gold border',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '5208', 'weight_grams': 500,
    },
    {
        'name': 'Madhubani Hand-Painted Cotton Saree',
        'cat': 'sarees', 'artisan': 'meera-devi', 'sku': 'SAR-003',
        'short_description': 'Hand-painted Madhubani art on soft cotton — each piece is a unique painting you can wear.',
        'description': 'This cotton saree is transformed into a canvas by Meera Devi, who paints traditional Mithila motifs — fish, lotus flowers, and the tree of life — directly onto the fabric using natural dyes. Every saree is one-of-a-kind.',
        'story': 'Mithila women have painted on walls and floors during rituals for centuries.',
        'care_instructions': 'Hand-wash in cold water with mild soap. Separate wash for first 2 uses.',
        'original_price': '5500.00', 'sale_price': '4799.00', 'gst_rate': '5.00',
        'stock': 5, 'material': 'Handloom cotton, natural colours',
        'dimensions': '6.3 metres', 'origin_state': 'Bihar',
        'colour': 'Black with multicolour motifs',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '5208', 'weight_grams': 450,
    },

    # ─── HANDLOOM ─────────────────────────────────────────────────────────
    {
        'name': 'Ikat Cotton Dupatta – Indigo and White',
        'cat': 'handloom', 'artisan': None, 'sku': 'HND-001',
        'short_description': 'Handwoven Odisha Ikat dupatta with resist-dyed indigo and white geometric patterns.',
        'description': 'Ikat is an ancient technique where yarn is tie-dyed in a precise pattern before weaving. This double-ikat dupatta features diamond and chevron patterns in indigo and white. Odisha Sambalpuri Ikat is GI-tagged.',
        'story': 'The technique requires months of preparation before the first thread is woven.',
        'care_instructions': 'Hand-wash in cold water. Dry in shade. Do not bleach.',
        'original_price': '1200.00', 'sale_price': '999.00', 'gst_rate': '5.00',
        'stock': 25, 'material': 'Handloom cotton', 'dimensions': '2.5 metres',
        'origin_state': 'Odisha', 'colour': 'Indigo blue and white',
        'is_featured': False, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '5208', 'weight_grams': 200,
    },
    {
        'name': 'Kutch Handwoven Wool Throw – Natural Tones',
        'cat': 'handloom', 'artisan': None, 'sku': 'HND-002',
        'short_description': 'Handwoven Kutch wool throw with traditional geometric patterns — warm and ethically made.',
        'description': 'Woven by artisan weavers in Kutch, Gujarat, this throw uses natural undyed wool in earthy tones with traditional Kutchi geometric motifs. Warm, durable, and completely chemical-free.',
        'story': 'Kutch weaving communities were devastated by the 2001 earthquake. These throws are woven by a revival cooperative of 30 women.',
        'care_instructions': 'Dry clean or gentle hand-wash in cold water. Do not tumble-dry. Dry flat.',
        'original_price': '3500.00', 'sale_price': '2999.00', 'gst_rate': '5.00',
        'stock': 15, 'material': 'Natural undyed wool', 'dimensions': '150 x 120 cm',
        'origin_state': 'Gujarat', 'colour': 'Ivory and grey',
        'is_featured': True, 'is_new': False, 'is_bestseller': False,
        'hsn_code': '5111', 'weight_grams': 900,
    },

    # ─── JEWELLERY ────────────────────────────────────────────────────────
    {
        'name': 'Cuttack Silver Filigree Earrings',
        'cat': 'jewellery', 'artisan': 'lakshmi-bai', 'sku': 'JWL-001',
        'short_description': 'Handmade 92.5 sterling silver Tarakasi filigree earrings — a 500-year-old Odisha craft.',
        'description': 'Tarakasi (silver filigree) from Cuttack uses fine 92.5 sterling silver wire, twisted and woven into intricate floral patterns by hand. Each pair takes 3-4 hours to complete.',
        'story': 'Lakshmi\'s family has practised this craft for 7 generations. The craft received UNESCO recognition in 2019.',
        'care_instructions': 'Store in an anti-tarnish pouch. Polish with a silver cloth. Avoid contact with perfume.',
        'original_price': '2800.00', 'sale_price': '2499.00', 'gst_rate': '3.00',
        'stock': 18, 'material': '92.5 sterling silver', 'dimensions': '4 cm drop',
        'origin_state': 'Odisha', 'colour': 'Silver',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '7113', 'weight_grams': 20,
    },
    {
        'name': 'Terracotta Jewellery Set – Necklace and Earrings',
        'cat': 'jewellery', 'artisan': 'ramesh-prajapati', 'sku': 'JWL-002',
        'short_description': 'Hand-painted terracotta necklace and earring set — lightweight, eco-friendly, and stunning.',
        'description': 'A matching necklace and earring set made from lightweight terracotta clay, hand-shaped into floral forms, oven-dried, and painted with natural mineral colours. Strung on strong silk thread.',
        'story': 'Terracotta jewellery was worn by Indian women millennia before metal jewellery existed.',
        'care_instructions': 'Keep dry. Do not expose to water. Store in the provided cotton pouch.',
        'original_price': '899.00', 'sale_price': '749.00', 'gst_rate': '3.00',
        'stock': 35, 'material': 'Terracotta clay, mineral colours, silk thread',
        'dimensions': 'Necklace 45cm; Earrings 3cm drop',
        'origin_state': 'West Bengal', 'colour': 'Terracotta red with gold accents',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '7117', 'weight_grams': 50,
    },
    {
        'name': 'Dhokra Brass Cuff Bracelet – Tribal Motifs',
        'cat': 'jewellery', 'artisan': 'gopal-vishwakarma', 'sku': 'JWL-003',
        'short_description': 'Handmade Dhokra brass cuff with tribal dancing figures — using the 4,000-year-old lost-wax technique.',
        'description': 'Cast using the Dhokra lost-wax technique, this cuff features tribal dancing figures. Gopal shapes a wax model, encases it in clay, then pours molten brass. No two Dhokra pieces are identical.',
        'story': 'The oldest known Dhokra figurine — the Dancing Girl of Mohenjo-daro — is over 4,000 years old.',
        'care_instructions': 'Polish with a dry cloth. A thin coat of coconut oil prevents tarnishing.',
        'original_price': '1800.00', 'sale_price': '1599.00', 'gst_rate': '3.00',
        'stock': 20, 'material': 'Cast brass (Dhokra lost-wax)',
        'dimensions': 'Adjustable, fits wrist 15-18 cm',
        'origin_state': 'Chhattisgarh', 'colour': 'Antique brass',
        'is_featured': False, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '7117', 'weight_grams': 80,
    },

    # ─── HOME DECOR ───────────────────────────────────────────────────────
    {
        'name': 'Madhubani Canvas Painting – Radha Krishna',
        'cat': 'home-decor', 'artisan': 'meera-devi', 'sku': 'DCR-001',
        'short_description': 'Large hand-painted Madhubani canvas of Radha-Krishna — a centrepiece for any home.',
        'description': 'Meera Devi paints this 24x18 inch canvas with the eternal lovers Radha and Krishna, surrounded by peacocks and lotus flowers, in the distinctive Mithila style with bold black outlines and vibrant natural colours.',
        'story': 'Madhubani painting was practised exclusively by women of Mithila on walls and floors of homes.',
        'care_instructions': 'Keep away from direct sunlight. Do not expose to moisture.',
        'original_price': '7500.00', 'sale_price': '6499.00', 'gst_rate': '12.00',
        'stock': 5, 'material': 'Canvas, natural colours', 'dimensions': '24 x 18 inches',
        'origin_state': 'Bihar', 'colour': 'Multicolour on ivory',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '9701', 'weight_grams': 400,
    },
    {
        'name': 'Dhokra Brass Oil Lamp – Tribal Design',
        'cat': 'home-decor', 'artisan': 'gopal-vishwakarma', 'sku': 'DCR-002',
        'short_description': 'Hand-cast Dhokra brass oil lamp with tribal figurines — stunning for festive decor and puja.',
        'description': 'Cast using the Dhokra lost-wax technique, the base features tribal women carrying pots. Lights up beautifully and serves as a dramatic decor piece when unlit. Suitable for puja, Diwali, and home decor.',
        'story': 'Dhokra lamps were once used in tribal ritual ceremonies across Chhattisgarh and Jharkhand.',
        'care_instructions': 'Wipe with a dry cloth after use. Polish occasionally with a soft brass cloth.',
        'original_price': '3200.00', 'sale_price': '2799.00', 'gst_rate': '12.00',
        'stock': 12, 'material': 'Cast brass (Dhokra)', 'dimensions': '15 cm tall',
        'origin_state': 'Chhattisgarh', 'colour': 'Antique brass',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '9405', 'weight_grams': 600,
    },
    {
        'name': 'Jute Macrame Wall Hanging – Natural',
        'cat': 'home-decor', 'artisan': 'shanti-devi', 'sku': 'DCR-003',
        'short_description': 'Handknotted jute macrame wall hanging with a boho-natural aesthetic — 100% natural jute.',
        'description': 'Handknotted entirely from natural golden jute rope, this macrame wall hanging features a large diamond net pattern with fringes. Mounted on a hand-finished bamboo dowel.',
        'story': 'Shanti\'s cooperative of 50 women in Murshidabad transformed from agricultural labourers to craft entrepreneurs.',
        'care_instructions': 'Dust regularly. Do not expose to moisture. Indoor use only.',
        'original_price': '1800.00', 'sale_price': '1499.00', 'gst_rate': '12.00',
        'stock': 20, 'material': '100% natural jute', 'dimensions': '60 x 90 cm including fringe',
        'origin_state': 'West Bengal', 'colour': 'Natural golden',
        'is_featured': False, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '5609', 'weight_grams': 250,
    },

    # ─── BAMBOO CRAFTS ────────────────────────────────────────────────────
    {
        'name': 'Bamboo Fruit Basket – Tribal Weave',
        'cat': 'bamboo-crafts', 'artisan': 'arjun-mahato', 'sku': 'BMB-001',
        'short_description': 'Handwoven bamboo fruit basket with Santali tribal weave — sturdy, sustainable, and beautiful.',
        'description': 'Arjun weaves this deep fruit basket from culm-split bamboo using the traditional hexagonal Santali weave. The bamboo is harvested from the community forest, sun-dried for 3 weeks, then woven into a functional and beautiful basket.',
        'story': 'The Santhal tribe has woven bamboo baskets for centuries. Their hexagonal chakra weave is unique to Jharkhand.',
        'care_instructions': 'Wipe with a damp cloth. Do not submerge in water. Dry in sunlight occasionally.',
        'original_price': '899.00', 'sale_price': '749.00', 'gst_rate': '5.00',
        'stock': 40, 'material': 'Culm-split natural bamboo', 'dimensions': '30 x 20 cm',
        'origin_state': 'Jharkhand', 'colour': 'Natural bamboo',
        'is_featured': False, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '4602', 'weight_grams': 300,
    },
    {
        'name': 'Bamboo Tripod Floor Lamp',
        'cat': 'bamboo-crafts', 'artisan': 'arjun-mahato', 'sku': 'BMB-002',
        'short_description': 'Handcrafted bamboo tripod floor lamp with woven bamboo shade — warm, eco-friendly lighting.',
        'description': 'This tripod floor lamp stands at 150 cm with three bamboo pole legs joined with woven cane and a handwoven bamboo drum shade (40 cm diameter). Fitted with an E27 socket. Creates a warm, dappled light pattern.',
        'story': 'Arjun designed this lamp and taught himself the joinery technique over six months.',
        'care_instructions': 'Keep away from moisture. Dust regularly. Use with a max 40W bulb.',
        'original_price': '5500.00', 'sale_price': '4799.00', 'gst_rate': '18.00',
        'stock': 8, 'material': 'Natural bamboo, cane, E27 socket',
        'dimensions': '150 cm tall, 40 cm shade',
        'origin_state': 'Jharkhand', 'colour': 'Natural bamboo',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '9405', 'weight_grams': 2500,
    },

    # ─── WOODEN CRAFTS ────────────────────────────────────────────────────
    {
        'name': 'Channapatna Wooden Toys – Animal Set of 6',
        'cat': 'wooden-crafts', 'artisan': 'suresh-agarwal', 'sku': 'WOD-001',
        'short_description': 'Set of 6 hand-turned Channapatna wooden toys — non-toxic vegetable dyes, safe for children.',
        'description': 'These 6 animal toys — elephant, horse, cow, peacock, rabbit, and duck — are hand-turned on a lathe from soft ivory wood and painted with non-toxic vegetable dyes. BIS-certified safe for children above 3 years.',
        'story': 'Channapatna toys were a royal craft of the Mysore Kingdom, patronised by Tipu Sultan.',
        'care_instructions': 'Wipe with a slightly damp cloth. Do not submerge in water.',
        'original_price': '1200.00', 'sale_price': '999.00', 'gst_rate': '12.00',
        'stock': 50, 'material': 'Ivory wood (Wrightia tinctoria), vegetable dyes',
        'dimensions': '8-10 cm each', 'origin_state': 'Karnataka',
        'colour': 'Multicolour',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '9503', 'weight_grams': 400,
    },
    {
        'name': 'Rajasthani Carved Sheesham Wood Photo Frame',
        'cat': 'wooden-crafts', 'artisan': None, 'sku': 'WOD-002',
        'short_description': 'Hand-carved sheesham wood photo frame with traditional Rajasthani floral and peacock motifs.',
        'description': 'Carved from solid sheesham (Indian rosewood) by craftsmen in Saharanpur, this 5x7 photo frame features deeply carved peacock and marigold motifs. Finished with a natural oil polish.',
        'story': 'Saharanpur\'s wood-carving craft is over 400 years old. Artisans train for 7-8 years.',
        'care_instructions': 'Dust with a soft cloth. Occasional light oiling maintains the finish.',
        'original_price': '1500.00', 'sale_price': '1299.00', 'gst_rate': '12.00',
        'stock': 30, 'material': 'Solid sheesham (rosewood)', 'dimensions': 'Fits 5x7 inch photo',
        'origin_state': 'Uttar Pradesh', 'colour': 'Natural rosewood',
        'is_featured': False, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '4414', 'weight_grams': 500,
    },

    # ─── ECO-FRIENDLY ─────────────────────────────────────────────────────
    {
        'name': 'Handwoven Jute Tote Bag – Madhubani Print',
        'cat': 'eco-friendly', 'artisan': 'shanti-devi', 'sku': 'ECO-001',
        'short_description': 'Sturdy handwoven jute tote bag with block-printed Madhubani motifs — 100% biodegradable.',
        'description': 'Made from 100% natural jute woven in West Bengal, this tote features hand block-printed Madhubani fish and lotus design in earthy mineral inks. Strong enough for grocery shopping, stylish enough for daily use.',
        'story': 'Shanti\'s cooperative moved from synthetic bags to 100% jute to reduce plastic in Murshidabad district.',
        'care_instructions': 'Wipe with a damp cloth. Do not machine-wash. Air dry in shade.',
        'original_price': '699.00', 'sale_price': '599.00', 'gst_rate': '5.00',
        'stock': 60, 'material': '100% natural jute, mineral inks',
        'dimensions': '38 x 42 cm (excluding handles)', 'origin_state': 'West Bengal',
        'colour': 'Natural jute with terracotta print',
        'is_featured': True, 'is_new': True, 'is_bestseller': True,
        'hsn_code': '6305', 'weight_grams': 200,
    },
    {
        'name': 'Kerala Coir Doormat – Natural Coconut Fibre',
        'cat': 'eco-friendly', 'artisan': None, 'sku': 'ECO-002',
        'short_description': 'Hand-tufted coir doormat from Kerala coconut fibre — hard-wearing, natural, and compostable.',
        'description': 'Handmade from Kerala coconut husks, this coir doormat is tufted by artisans in Alappuzha and backed with natural latex rubber. Extremely durable, naturally anti-bacterial, and 100% compostable.',
        'story': 'Kerala is the world\'s largest producer of coir. This cooperative has worked with coir for four generations.',
        'care_instructions': 'Shake or brush to remove dirt. Hose down occasionally. Dry in sunlight.',
        'original_price': '899.00', 'sale_price': '749.00', 'gst_rate': '5.00',
        'stock': 45, 'material': 'Natural coir, natural latex backing', 'dimensions': '60 x 90 cm',
        'origin_state': 'Kerala', 'colour': 'Natural brown',
        'is_featured': False, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '5705', 'weight_grams': 1200,
    },

    # ─── GIFT ITEMS ───────────────────────────────────────────────────────
    {
        'name': 'Artisan Diwali Gift Hamper – Deluxe',
        'cat': 'gift-items', 'artisan': None, 'sku': 'GFT-001',
        'short_description': 'Premium Diwali hamper with terracotta diyas, Dhokra brass lamp, jute tote, and incense — curated with love.',
        'description': 'Our Diwali Deluxe hamper contains: 3 hand-painted terracotta diyas, 1 Dhokra brass lamp, 1 packet of natural agarbatti (incense), 1 hand block-printed cotton tote, and 1 personalised greeting card. Packaged in a hand-woven jute basket.',
        'story': 'Every item in this hamper is sourced directly from the artisans featured on our platform.',
        'care_instructions': 'See individual item care instructions included in the hamper.',
        'original_price': '3500.00', 'sale_price': '2999.00', 'gst_rate': '12.00',
        'stock': 20, 'material': 'Multiple (terracotta, brass, jute, cotton)',
        'dimensions': 'Jute basket 30 x 25 cm', 'origin_state': 'West Bengal',
        'colour': 'Mixed',
        'is_featured': True, 'is_new': True, 'is_bestseller': False,
        'hsn_code': '9999', 'weight_grams': 1500,
    },
    {
        'name': 'Channapatna Wooden Baby Rattle',
        'cat': 'gift-items', 'artisan': 'suresh-agarwal', 'sku': 'GFT-002',
        'short_description': 'BIS-certified Channapatna wooden baby rattle with non-toxic natural dyes — a perfect new baby gift.',
        'description': 'A round Channapatna rattle hand-turned from ivory wood and painted with natural vegetable dyes. Smooth, lightweight, and perfectly sized for little hands. BIS IS 9873 certified, non-toxic. Gift-wrapped in recycled paper.',
        'story': 'Channapatna wooden rattles have been given as birth gifts in Karnataka for centuries.',
        'care_instructions': 'Wipe with a damp cloth. For children above 6 months.',
        'original_price': '599.00', 'sale_price': '499.00', 'gst_rate': '12.00',
        'stock': 70, 'material': 'Ivory wood (Wrightia tinctoria), vegetable dyes',
        'dimensions': '8 cm diameter', 'origin_state': 'Karnataka',
        'colour': 'Red and yellow',
        'is_featured': False, 'is_new': True, 'is_bestseller': True,
        'hsn_code': '9503', 'weight_grams': 80,
    },
    {
        'name': 'Warli Art Mango Wood Table Clock',
        'cat': 'gift-items', 'artisan': None, 'sku': 'GFT-003',
        'short_description': 'Handpainted Warli tribal art on a mango wood table clock — a unique desk gift.',
        'description': 'A mango wood table clock hand-painted with white Warli tribal motifs — dancing figures, trees, and animals — on a warm brown base. Battery-operated quartz movement (AA battery included).',
        'story': 'Warli painting from Maharashtra is one of India\'s oldest tribal art forms, dating back 2,500 years.',
        'care_instructions': 'Wipe with a dry soft cloth. Keep away from moisture. Replace battery annually.',
        'original_price': '1800.00', 'sale_price': '1499.00', 'gst_rate': '12.00',
        'stock': 25, 'material': 'Mango wood, acrylic colours, quartz movement',
        'dimensions': '18 x 18 x 4 cm', 'origin_state': 'Maharashtra',
        'colour': 'Brown with white motifs',
        'is_featured': True, 'is_new': False, 'is_bestseller': True,
        'hsn_code': '9103', 'weight_grams': 350,
    },
]


class Command(BaseCommand):
    help = 'Seeds the database with artisan marketplace data (categories, artisans, products).'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush', action='store_true',
            help='Delete all existing products, artisans, and categories before seeding.'
        )

    def handle(self, *args, **options):
        if options['flush']:
            self._flush_data()
        self.stdout.write(self.style.HTTP_INFO('\nSeeding Artisan Store database...'))
        self._create_categories()
        self._create_artisans()
        self._create_products()
        self.stdout.write(self.style.SUCCESS('\nDatabase seeded successfully!\n'))

    def _flush_data(self):
        from apps.products.models import Product, Artisan, Category
        count_p = Product.objects.count()
        count_a = Artisan.objects.count()
        count_c = Category.objects.count()
        Product.objects.all().delete()
        Artisan.objects.all().delete()
        Category.objects.all().delete()
        self.stdout.write(self.style.WARNING(
            f'  Flushed {count_p} products, {count_a} artisans, {count_c} categories.'
        ))

    def _create_categories(self):
        from apps.products.models import Category
        created = 0
        for cat_data in CATEGORIES:
            slug = slugify(cat_data['name'])
            _, is_new = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    'name': cat_data['name'],
                    'order': cat_data['order'],
                    'description': cat_data['description'],
                    'is_active': True,
                    'meta_title': f'Buy {cat_data["name"]} Online | Artisan Store',
                    'meta_description': cat_data['description'],
                }
            )
            if is_new:
                created += 1
        self.stdout.write(f'  Categories: {created} created / {len(CATEGORIES) - created} already existed.')

    def _create_artisans(self):
        from apps.products.models import Artisan
        created = 0
        for a_data in ARTISANS:
            slug = slugify(a_data['name'])
            _, is_new = Artisan.objects.get_or_create(
                slug=slug,
                defaults={**a_data}
            )
            if is_new:
                created += 1
        self.stdout.write(f'  Artisans: {created} created / {len(ARTISANS) - created} already existed.')

    def _create_products(self):
        from apps.products.models import Category, Artisan, Product

        cat_map = {c.slug: c for c in Category.objects.all()}
        artisan_map = {a.slug: a for a in Artisan.objects.all()}

        created = 0
        for raw in PRODUCTS:
            p_data = raw.copy()  # avoid mutating the module-level constant
            cat_slug = p_data.pop('cat')
            artisan_slug = p_data.pop('artisan')
            sku = p_data.pop('sku')

            category = cat_map.get(cat_slug)
            if not category:
                self.stdout.write(self.style.WARNING(
                    f'  Category not found: {cat_slug} — skipping SKU {sku}'
                ))
                continue

            artisan = artisan_map.get(artisan_slug) if artisan_slug else None

            slug = slugify(p_data['name'])
            base_slug = slug
            counter = 1
            while Product.objects.filter(slug=slug).exclude(sku=sku).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1

            defaults = {
                **p_data,
                'slug': slug,
                'category': category,
                'artisan': artisan,
                'status': 'ACTIVE',
            }
            # Convert string decimals to Decimal objects
            for field in ('original_price', 'sale_price', 'gst_rate'):
                defaults[field] = Decimal(str(defaults[field]))

            _, is_new = Product.objects.get_or_create(sku=sku, defaults=defaults)
            if is_new:
                created += 1

        self.stdout.write(f'  Products: {created} created / {len(PRODUCTS) - created} already existed.')
