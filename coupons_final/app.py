from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = "shopdeals_secret_2024"

# ── SQLite configuration ──
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'coupon_db.sqlite3')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# ════════════════════════════════
#  MODELS
# ════════════════════════════════

class User(db.Model):
    __tablename__ = 'users'
    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(100), unique=True, nullable=False)
    password   = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now())

class Brand(db.Model):
    __tablename__ = 'brands'
    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50))
    color    = db.Column(db.String(20))
    products = db.relationship('Product', backref='brand', lazy=True)
    coupons  = db.relationship('Coupon',  backref='brand', lazy=True)

class Product(db.Model):
    __tablename__ = 'products'
    id        = db.Column(db.Integer, primary_key=True)
    brand_id  = db.Column(db.Integer, db.ForeignKey('brands.id'))
    name      = db.Column(db.String(200), nullable=False)
    price     = db.Column(db.Numeric(10, 2), nullable=False)
    image_url = db.Column(db.Text, nullable=False)

class Coupon(db.Model):
    __tablename__ = 'coupons'
    id               = db.Column(db.Integer, primary_key=True)
    code             = db.Column(db.String(50), unique=True, nullable=False)
    brand_id         = db.Column(db.Integer, db.ForeignKey('brands.id'), nullable=True)
    discount_percent = db.Column(db.Integer, nullable=False)
    min_order        = db.Column(db.Numeric(10, 2), default=0)
    max_uses         = db.Column(db.Integer, default=100)
    used_count       = db.Column(db.Integer, default=0)
    is_active        = db.Column(db.Boolean, default=True)

class Cart(db.Model):
    __tablename__ = 'cart'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity   = db.Column(db.Integer, default=1)
    product    = db.relationship('Product', backref='cart_items')

class Order(db.Model):
    __tablename__ = 'orders'
    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    total_amount    = db.Column(db.Numeric(10, 2), nullable=False)
    discount_amount = db.Column(db.Numeric(10, 2), default=0)
    coupon_code     = db.Column(db.String(50), nullable=True)
    final_amount    = db.Column(db.Numeric(10, 2), nullable=False)
    status          = db.Column(db.String(50), default='Placed')
    created_at      = db.Column(db.DateTime, server_default=db.func.now())
    items           = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    __tablename__ = 'order_items'
    id         = db.Column(db.Integer, primary_key=True)
    order_id   = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    quantity   = db.Column(db.Integer, nullable=False)
    price      = db.Column(db.Numeric(10, 2), nullable=False)
    product    = db.relationship('Product')


# ════════════════════════════════
#  SEED DATA
# ════════════════════════════════

def seed_data():
    """Populate brands, products and coupons if the DB is empty."""
    if Brand.query.first():
        return  # already seeded

    brands = [
        Brand(name='Nike',   category='Sports',  color='#111111'),
        Brand(name='Adidas', category='Sports',  color='#000000'),
        Brand(name='Puma',   category='Sports',  color='#E31837'),
        Brand(name='Levis',  category='Fashion', color='#C8102E'),
        Brand(name='H&M',    category='Fashion', color='#E50010'),
        Brand(name='Zara',   category='Fashion', color='#2C2C2C'),
    ]
    db.session.add_all(brands)
    db.session.flush()   # get IDs

    nike, adidas, puma, levis, hm, zara = brands

    products = [
        Product(brand_id=nike.id,   name='Nike Air Max 270',       price=1299.00, image_url='https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=nike.id,   name='Nike Air Force 1 Low',   price=1199.00, image_url='https://images.unsplash.com/photo-1600185365926-3a2ce3cdb9eb?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=nike.id,   name='Nike Dri-FIT Sport Tee', price=399.00,  image_url='https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=adidas.id, name='Adidas Snapback Cap',    price=249.00,  image_url='https://images.unsplash.com/photo-1588850561407-ed78c282e89b?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=puma.id,   name='Puma RS-X Sneakers',     price=999.00,  image_url='https://images.unsplash.com/photo-1606107557195-0e29a4b5b4aa?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=puma.id,   name='Puma Pullover Hoodie',   price=549.00,  image_url='https://images.unsplash.com/photo-1509942774463-acf339cf87d5?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=levis.id,  name='Levis 501 Original Jeans',    price=899.00,  image_url='https://images.unsplash.com/photo-1542272604-787c3835535d?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=levis.id,  name='Levis Trucker Denim Jacket',  price=1199.00, image_url='https://images.unsplash.com/photo-1551537482-f2075a1d41f2?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=hm.id,     name='H&M Classic White Tee',  price=199.00,  image_url='https://images.unsplash.com/photo-1581655353564-df123a1eb820?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=hm.id,     name='H&M Slim Fit Chinos',    price=499.00,  image_url='https://images.unsplash.com/photo-1624378439575-d8705ad7ae80?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=zara.id,   name='Zara Slim Fit Dress Shirt', price=649.00,  image_url='https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=500&h=500&fit=crop&q=80'),
        Product(brand_id=zara.id,   name='Zara Tailored Blazer',   price=1499.00, image_url='https://images.unsplash.com/photo-1507679799987-c73779587ccf?w=500&h=500&fit=crop&q=80'),
    ]
    db.session.add_all(products)
    db.session.flush()

    coupons = [
        Coupon(code='NIKE10',    brand_id=nike.id,   discount_percent=10, min_order=500.00,  max_uses=100),
        Coupon(code='NIKE20',    brand_id=nike.id,   discount_percent=20, min_order=1000.00, max_uses=100),
        Coupon(code='ADI15',     brand_id=adidas.id, discount_percent=15, min_order=500.00,  max_uses=100),
        Coupon(code='ADI25',     brand_id=adidas.id, discount_percent=25, min_order=1200.00, max_uses=100),
        Coupon(code='PUMA20',    brand_id=puma.id,   discount_percent=20, min_order=600.00,  max_uses=100),
        Coupon(code='LEVIS10',   brand_id=levis.id,  discount_percent=10, min_order=400.00,  max_uses=100),
        Coupon(code='HM30',      brand_id=hm.id,     discount_percent=30, min_order=300.00,  max_uses=100),
        Coupon(code='ZARA15',    brand_id=zara.id,   discount_percent=15, min_order=700.00,  max_uses=100),
        Coupon(code='SAVE5',     brand_id=None,      discount_percent=5,  min_order=0.00,    max_uses=300),
        Coupon(code='WELCOME10', brand_id=None,      discount_percent=10, min_order=0.00,    max_uses=300),
    ]
    db.session.add_all(coupons)
    db.session.commit()
    print("✅ Database seeded successfully!")


# ════════════════════════════════
#  HELPER
# ════════════════════════════════

def get_cart_count():
    if 'user_id' not in session:
        return 0
    return sum(r.quantity for r in Cart.query.filter_by(user_id=session['user_id']).all())


# ════════════════════════════════
#  AUTH
# ════════════════════════════════

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name, email, pw = request.form['name'].strip(), request.form['email'].strip(), request.form['password']
        if User.query.filter_by(email=email).first():
            flash('Email already registered!', 'error')
        else:
            db.session.add(User(name=name, email=email, password=generate_password_hash(pw)))
            db.session.commit()
            flash('Account created! Please login.', 'success')
            return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/', methods=['GET', 'POST'])
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email, pw = request.form['email'].strip(), request.form['password']
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, pw):
            session['user_id']   = user.id
            session['user_name'] = user.name
            flash(f"Welcome back, {user.name.split()[0]}! 👋", 'success')
            return redirect(url_for('home'))
        flash('Incorrect email or password.', 'error')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('login'))


# ════════════════════════════════
#  HOME & BRAND FILTER
# ════════════════════════════════

@app.route('/home')
def home():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('home.html',
        products=db.session.query(Product).join(Brand).all(),
        brands=Brand.query.all(),
        coupons=Coupon.query.filter_by(is_active=True).all(),
        cart_count=get_cart_count(),
        current_brand=None, brand_coupons=[])

@app.route('/brand/<int:brand_id>')
def brand_products(brand_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    cb = Brand.query.get_or_404(brand_id)
    return render_template('home.html',
        products=Product.query.filter_by(brand_id=brand_id).all(),
        brands=Brand.query.all(),
        coupons=Coupon.query.filter_by(is_active=True).all(),
        cart_count=get_cart_count(),
        current_brand=cb,
        brand_coupons=Coupon.query.filter_by(brand_id=brand_id, is_active=True).all())


# ════════════════════════════════
#  CART
# ════════════════════════════════

@app.route('/add_to_cart/<int:product_id>')
def add_to_cart(product_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    existing = Cart.query.filter_by(user_id=session['user_id'], product_id=product_id).first()
    if existing:
        existing.quantity += 1
    else:
        db.session.add(Cart(user_id=session['user_id'], product_id=product_id, quantity=1))
    db.session.commit()
    flash('Added to cart! 🛒', 'success')
    return redirect(request.referrer or url_for('home'))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    items   = Cart.query.filter_by(user_id=session['user_id']).all()
    total   = sum(float(i.product.price) * i.quantity for i in items)
    cart_brand_ids = list({i.product.brand_id for i in items})
    return render_template('cart.html',
        items=items, total=total,
        coupons=Coupon.query.filter_by(is_active=True).all(),
        cart_brand_ids=cart_brand_ids,
        cart_count=get_cart_count())

@app.route('/remove_from_cart/<int:cart_id>')
def remove_from_cart(cart_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    item = Cart.query.filter_by(id=cart_id, user_id=session['user_id']).first()
    if item:
        db.session.delete(item)
        db.session.commit()
        flash('Item removed.', 'success')
    return redirect(url_for('cart'))


# ════════════════════════════════
#  APPLY COUPON  (AJAX)
# ════════════════════════════════

@app.route('/apply_coupon', methods=['POST'])
def apply_coupon():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please login first.'})

    code       = request.form.get('code', '').strip().upper()
    cart_total = float(request.form.get('total', 0))
    coupon     = Coupon.query.filter_by(code=code, is_active=True).first()

    if not coupon:
        return jsonify({'success': False, 'message': 'Invalid or expired coupon!'})
    if coupon.used_count >= coupon.max_uses:
        return jsonify({'success': False, 'message': 'Coupon usage limit reached!'})

    cart_items = Cart.query.filter_by(user_id=session['user_id']).all()
    item_info  = [{'cart_id': c.id, 'brand_id': c.product.brand_id,
                   'brand_name': c.product.brand.name,
                   'subtotal': float(c.product.price) * c.quantity} for c in cart_items]

    # ── BRAND-SPECIFIC ────────────────────────────────────────
    if coupon.brand_id:
        brand      = Brand.query.get(coupon.brand_id)
        brand_name = brand.name if brand else 'that brand'
        brand_ids  = {ci['brand_id'] for ci in item_info}

        if coupon.brand_id not in brand_ids:
            return jsonify({'success': False,
                'message': f'This coupon is only for {brand_name} products. Add a {brand_name} item first!'})

        brand_sub = sum(ci['subtotal'] for ci in item_info if ci['brand_id'] == coupon.brand_id)
        other_sub = cart_total - brand_sub

        if brand_sub < float(coupon.min_order):
            return jsonify({'success': False,
                'message': f'Min {brand_name} order ₹{int(coupon.min_order)} required. '
                           f'Your {brand_name} items: ₹{int(brand_sub)}.'})

        discount = round(brand_sub * coupon.discount_percent / 100, 2)
        final    = round(cart_total - discount, 2)

        items_out = []
        for ci in item_info:
            if ci['brand_id'] == coupon.brand_id:
                saved = round(ci['subtotal'] * coupon.discount_percent / 100, 2)
                items_out.append({'cart_id': ci['cart_id'], 'discounted': True,
                    'original': ci['subtotal'], 'after_discount': round(ci['subtotal'] - saved, 2), 'saved': saved})
            else:
                items_out.append({'cart_id': ci['cart_id'], 'discounted': False,
                    'original': ci['subtotal'], 'after_discount': ci['subtotal'], 'saved': 0})

        return jsonify({'success': True, 'is_brand_coupon': True,
            'brand_name': brand_name, 'brand_id': coupon.brand_id,
            'discount_percent': coupon.discount_percent,
            'brand_subtotal': round(brand_sub, 2), 'other_subtotal': round(other_sub, 2),
            'discount_amount': discount, 'final_amount': final, 'items': items_out,
            'message': f'{coupon.discount_percent}% off on {brand_name} items only!'})

    # ── GLOBAL ───────────────────────────────────────────────
    if cart_total < float(coupon.min_order):
        return jsonify({'success': False, 'message': f'Minimum order ₹{int(coupon.min_order)} required!'})

    discount = round(cart_total * coupon.discount_percent / 100, 2)
    final    = round(cart_total - discount, 2)
    items_out = []
    for ci in item_info:
        saved = round(ci['subtotal'] * coupon.discount_percent / 100, 2)
        items_out.append({'cart_id': ci['cart_id'], 'discounted': True,
            'original': ci['subtotal'], 'after_discount': round(ci['subtotal'] - saved, 2), 'saved': saved})

    return jsonify({'success': True, 'is_brand_coupon': False, 'brand_name': None,
        'discount_percent': coupon.discount_percent,
        'brand_subtotal': None, 'other_subtotal': None,
        'discount_amount': discount, 'final_amount': final, 'items': items_out,
        'message': f'{coupon.discount_percent}% off on your entire order!'})


# ════════════════════════════════
#  PLACE ORDER
# ════════════════════════════════

@app.route('/place_order', methods=['POST'])
def place_order():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    coupon_code     = request.form.get('coupon_code', '').strip()
    discount_amount = float(request.form.get('discount_amount', 0))
    cart_items      = Cart.query.filter_by(user_id=session['user_id']).all()
    if not cart_items:
        flash('Your cart is empty!', 'error')
        return redirect(url_for('cart'))
    total = sum(float(i.product.price) * i.quantity for i in cart_items)
    final = round(total - discount_amount, 2)
    order = Order(user_id=session['user_id'], total_amount=total,
                  discount_amount=discount_amount, coupon_code=coupon_code or None, final_amount=final)
    db.session.add(order)
    db.session.flush()
    for item in cart_items:
        db.session.add(OrderItem(order_id=order.id, product_id=item.product_id,
                                 quantity=item.quantity, price=item.product.price))
    if coupon_code:
        c = Coupon.query.filter_by(code=coupon_code).first()
        if c: c.used_count += 1
    Cart.query.filter_by(user_id=session['user_id']).delete()
    db.session.commit()
    flash('Order placed successfully! 🎉', 'success')
    return redirect(url_for('orders'))


# ════════════════════════════════
#  ORDERS
# ════════════════════════════════

@app.route('/orders')
def orders():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return render_template('orders.html',
        orders=Order.query.filter_by(user_id=session['user_id']).order_by(Order.created_at.desc()).all(),
        cart_count=get_cart_count())


if __name__ == '__main__':
    with app.app_context():
        db.create_all()   # creates coupon_db.sqlite3 and all tables
        seed_data()       # inserts brands, products, coupons
    app.run(debug=True)
