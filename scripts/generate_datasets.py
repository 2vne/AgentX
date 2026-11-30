import os
import json
import random
import csv

os.makedirs('data/challenge1', exist_ok=True)
os.makedirs('data/challenge2', exist_ok=True)

random.seed(42)

# Challenge 1: 1,000 catalogue products
categories = [
    'running shoes', 'casual shoes', 'sneakers', 't-shirt', 'hoodie',
    'backpack', 'smartwatch', 'headphones', 'jacket', 'jeans'
]
colours = ['black', 'white', 'red', 'blue', 'green', 'grey', 'navy', 'yellow', 'olive', 'brown']
apparel_sizes = ['S', 'M', 'L', 'XL', 'XXL']
shoe_sizes = ['6', '7', '8', '9', '10', '11', '12']
accessory_sizes = ['One Size', 'Standard', 'Medium']
brands = ['Nike', 'Adidas', 'Puma', 'Reebok', 'Apple', 'Sony', 'Boat', 'Levis', 'Zara', 'Woodland']

products = []
prod_id_counter = 1

for cat in categories:
    cat_brands = brands if cat not in ['smartwatch', 'headphones'] else ['Apple', 'Sony', 'Boat', 'Samsung', 'Noise']
    sizes = shoe_sizes if 'shoes' in cat or cat == 'sneakers' else (apparel_sizes if cat in ['t-shirt', 'hoodie', 'jacket', 'jeans'] else accessory_sizes)
    
    # 100 products per category -> 1,000 products
    for i in range(100):
        brand = random.choice(cat_brands)
        col = random.choice(colours)
        sz = random.choice(sizes)
        if cat in ['smartwatch', 'headphones']:
            price = random.choice([1499, 1999, 2499, 2999, 4999, 7999, 9999, 14999, 19999])
        elif 'shoes' in cat or cat == 'sneakers':
            price = random.choice([1299, 1799, 1999, 2499, 2999, 3499, 3999, 4999, 5999])
        elif cat in ['jacket', 'jeans']:
            price = random.choice([1499, 1999, 2499, 2999, 3999, 4999])
        else:
            price = random.choice([599, 799, 999, 1299, 1499, 1999])
        
        name = f"{brand} {col.capitalize()} {cat.title()} {sz}"
        p = {
            'id': f'P{prod_id_counter:04d}',
            'name': name,
            'category': cat,
            'colour': col,
            'size': sz,
            'price': price,
            'brand': brand,
            'stock': random.randint(5, 50)
        }
        products.append(p)
        prod_id_counter += 1

# Write catalogue.csv
with open('data/challenge1/catalogue.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['id', 'name', 'category', 'colour', 'size', 'price', 'brand', 'stock'])
    writer.writeheader()
    writer.writerows(products)

print(f"Generated catalogue.csv with {len(products)} products")

dev_samples = []

# 1. 180 Standard queries
for idx in range(180):
    target = random.choice(products)
    budget = target['price'] + random.choice([100, 300, 500, 1000])
    size_word = random.choice([target['size'], f"size {target['size']}"])
    
    col = target['colour']
    cat = target['category']
    br = target['brand']
    templates = [
        f"show me {col} {cat} {size_word} under {budget} from {br}",
        f"looking for {br} {col} {cat} {size_word} below {budget}",
        f"I want {col} {cat} by {br} in {size_word} price under {budget}",
        f"find {br} {cat} in {col} colour {size_word} under {budget}"
    ]
    query = random.choice(templates)
    dev_samples.append({
        'id': f'dev-{idx+1:03d}',
        'query': query,
        'words': query.split(),
        'target_filters': {
            'category': target['category'],
            'colour': target['colour'],
            'size': target['size'],
            'max_price': budget,
            'brand': target['brand']
        },
        'target_product_id': target['id'],
        'type': 'standard'
    })

# 2. 60 Mid-request corrections ('black - no wait, white', 'Nike no wait Adidas')
for idx in range(60):
    target = random.choice(products)
    wrong_colour = random.choice([c for c in colours if c != target['colour']])
    budget = target['price'] + random.choice([200, 500])
    col = target['colour']
    cat = target['category']
    br = target['brand']
    sz = target['size']
    
    correction_templates = [
        f"show me {wrong_colour} -- no wait, {col} {cat} size {sz} under {budget} {br}",
        f"looking for {br} in {wrong_colour} actually make that {col} {cat} size {sz} under {budget}",
        f"I need {cat} {wrong_colour} colour wait scratch that {col} size {sz} from {br} under {budget}",
        f"find {br} {cat} in {wrong_colour} no wait {col} size {sz} budget {budget}"
    ]
    query = random.choice(correction_templates)
    dev_samples.append({
        'id': f'dev-{180+idx+1:03d}',
        'query': query,
        'words': query.split(),
        'target_filters': {
            'category': target['category'],
            'colour': target['colour'],
            'size': target['size'],
            'max_price': budget,
            'brand': target['brand']
        },
        'target_product_id': target['id'],
        'type': 'correction'
    })

# 3. 30 Late constraints ('black sneakers under 3000... oh and size 9, Nike')
for idx in range(30):
    target = random.choice(products)
    budget = target['price'] + 500
    col = target['colour']
    cat = target['category']
    br = target['brand']
    sz = target['size']
    query = f"I want {col} {cat} under {budget} ... oh and brand {br} size {sz}"
    dev_samples.append({
        'id': f'dev-{240+idx+1:03d}',
        'query': query,
        'words': query.split(),
        'target_filters': {
            'category': target['category'],
            'colour': target['colour'],
            'size': target['size'],
            'max_price': budget,
            'brand': target['brand']
        },
        'target_product_id': target['id'],
        'type': 'late_constraint'
    })

# 4. 30 Hinglish code-mixed queries ('mujhe kala running shoes chahiye size nau me under do hazaar')
hindi_colours = {'black': 'kala', 'white': 'safed', 'red': 'laal', 'blue': 'neela', 'green': 'hara', 'grey': 'grey'}
hindi_nums = {'6': 'cheh', '7': 'saat', '8': 'aath', '9': 'nau', '10': 'dus', 'S': 'small', 'M': 'medium', 'L': 'large', 'XL': 'extra large'}

for idx in range(30):
    target = random.choice(products)
    h_col = hindi_colours.get(target['colour'], target['colour'])
    h_sz = hindi_nums.get(target['size'], target['size'])
    budget = target['price'] + 400
    cat = target['category']
    br = target['brand']
    
    hinglish_templates = [
        f"mujhe {h_col} {cat} chahiye size {h_sz} me under {budget} {br} ka",
        f"{br} ka {h_col} {cat} dikhao size {h_sz} budget {budget} se kam",
        f"ek achha {cat} {h_col} colour me size {h_sz} {br} under {budget}",
        f"bhai {br} {h_col} {cat} size {h_sz} me chahiye {budget} tak"
    ]
    query = random.choice(hinglish_templates)
    dev_samples.append({
        'id': f'dev-{270+idx+1:03d}',
        'query': query,
        'words': query.split(),
        'target_filters': {
            'category': target['category'],
            'colour': target['colour'],
            'size': target['size'],
            'max_price': budget,
            'brand': target['brand']
        },
        'target_product_id': target['id'],
        'type': 'hinglish'
    })

with open('data/challenge1/dev.jsonl', 'w', encoding='utf-8') as f:
    for s in dev_samples:
        f.write(json.dumps(s) + '\n')

print(f"Generated dev.jsonl with {len(dev_samples)} queries")

# Challenge 2: store.csv (100 products) and policy.json
store_items = []
c2_cats = ['Cloud Infrastructure', 'Hardware & Networking', 'Enterprise Software', 'AI Compute', 'Office Workstations']
for i in range(1, 101):
    c = random.choice(c2_cats)
    cost = random.randint(5000, 150000) * 100
    margin = random.uniform(0.18, 0.40)
    price = int(cost / (1 - margin))
    store_items.append({
        'id': f'ST-{i:03d}',
        'sku': f'SKU-{c[:3].upper()}-{i:03d}',
        'name': f'Enterprise {c} Unit {i}',
        'category': c,
        'cost_price_paise': cost,
        'selling_price_paise': price,
        'available_inventory': random.randint(10, 500)
    })

with open('data/challenge2/store.csv', 'w', newline='', encoding='utf-8') as f:
    writer = csv.DictWriter(f, fieldnames=['id', 'sku', 'name', 'category', 'cost_price_paise', 'selling_price_paise', 'available_inventory'])
    writer.writeheader()
    writer.writerows(store_items)

policy = {
    'global': {
        'max_rounds': 10,
        'min_overall_margin_pct': 0.15,
        'max_overall_discount_pct': 0.25,
        'strict_inventory_lock': True
    },
    'categories': [
        {'category': c, 'min_margin_pct': 0.15, 'max_discount_pct': 0.25, 'volume_discount_threshold': 5, 'volume_discount_pct': 0.05}
        for c in c2_cats
    ]
}

with open('data/challenge2/policy.json', 'w', encoding='utf-8') as f:
    json.dump(policy, f, indent=2)

print("Generated Challenge 2 store.csv and policy.json")
