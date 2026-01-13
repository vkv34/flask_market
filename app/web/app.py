# app/web/app.py
import os
from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    current_user,
    login_required,
)
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from dotenv import load_dotenv
from models import *
from decimal import Decimal
from datetime import datetime


class Config:
    SQLALCHEMY_DATABASE_URI = "sqlite:///market.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = "dev-secret"


# # ===== КАТАЛОГ =====
# products = {
#     1: Products(1, "Куртка РГУ им. А.Н. Косыгина", 6500, "images/1.jpg"),
#     2: Products(2, "Свитшот РГУ 1", 2500, "images/2.jpg"),
#     3: Products(3, "Свитшот РГУ 2", 2500, "images/3.jpg"),
#     4: Products(4, "Свитшот РГУ 3", 2500, "images/4.jpg"),
#     5: Products(5, "Футболка РГУ 1", 1500, "images/5.jpg"),
#     6: Products(6, "Футболка РГУ 2", 1500, "images/6.jpg"),
# }


dotenv_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(dotenv_path)

# # Конфигурация
# DATABASE_URL = os.getenv("DATABASE_URL")
# if not DATABASE_URL:
#     raise RuntimeError("DATABASE_URL не задан!")


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    with app.app_context():
        db.create_all()
        seed_data()

    return app


def seed_data():
    """
    Заполняем БД тестовыми данными (один раз)
    """
    from models import (
        Roles,
        Users,
        Products,
        Characteristics,
        ProductCharacteristics,
        OrderStatuses,
    )

    # ===== РОЛИ =====
    admin_role = Roles.query.filter_by(name="admin").first()
    user_role = Roles.query.filter_by(name="user").first()

    if not admin_role:
        admin_role = Roles(name="admin")
        db.session.add(admin_role)

    if not user_role:
        user_role = Roles(name="user")
        db.session.add(user_role)

    db.session.commit()

    # ===== ПОЛЬЗОВАТЕЛЬ =====
    user = Users.query.filter_by(email="test@test.ru").first()
    if not user:
        user = Users(
            username="test",
            email="test@test.ru",
            role_id=user_role.id,
        )
        user.set_password("123456")
        db.session.add(user)
        db.session.commit()

    # ===== ТОВАРЫ =====
    def get_or_create_product(**kwargs):
        product = Products.query.filter_by(name=kwargs["name"]).first()
        if not product:
            product = Products(**kwargs)
            db.session.add(product)
            db.session.commit()
        return product

    jacket = get_or_create_product(
        name="Куртка РГУ им. А.Н. Косыгина",
        price=6500,
        image_url="/static/images/1.jpg",
        stock=10,
        description="Официальная куртка",
    )

    get_or_create_product(
        name="Свитшот РГУ им. А.Н. Косыгина 1",
        price=2500,
        image_url="/static/images/2.jpg",
        stock=25,
        description="Классический свитшот с эмблемой университета.",
    )

    get_or_create_product(
        name="Свитшот РГУ им. А.Н. Косыгина 3",
        price=2500,
        image_url="/static/images/3.jpg",
        stock=25,
        description="Свитшот с минималистичным дизайном.",
    )

    get_or_create_product(
        name="Футболка РГУ им. А.Н. Косыгина 1",
        price=1500,
        image_url="/static/images/4.jpg",
        stock=25,
        description="Базовая футболка с крупным логотипом.",
    )

    get_or_create_product(
        name="Футболка РГУ им. А.Н. Косыгина 2",
        price=1500,
        image_url="/static/images/6.jpg",
        stock=25,
        description="Футболка с контрастным дизайном.",
    )

    # ===== ХАРАКТЕРИСТИКИ =====
    material = Characteristics.query.filter_by(name="Материал").first()
    if not material:
        material = Characteristics(name="Материал")
        db.session.add(material)

    color = Characteristics.query.filter_by(name="Цвет").first()
    if not color:
        color = Characteristics(name="Цвет")
        db.session.add(color)

    db.session.commit()

    # ===== СВЯЗЬ ТОВАР–ХАРАКТЕРИСТИКА =====
    if not ProductCharacteristics.query.filter_by(
        product_id=jacket.id,
        characteristic_id=material.id,
    ).first():
        db.session.add(
            ProductCharacteristics(
                product_id=jacket.id,
                characteristic_id=material.id,
                value="Полиэстер",
            )
        )

    if not ProductCharacteristics.query.filter_by(
        product_id=jacket.id,
        characteristic_id=color.id,
    ).first():
        db.session.add(
            ProductCharacteristics(
                product_id=jacket.id,
                characteristic_id=color.id,
                value="Синий",
            )
        )

    # ===== СТАТУСЫ ЗАКАЗОВ =====
    for status_name in ["Новый", "Оплачен", "Отправлен"]:
        if not OrderStatuses.query.filter_by(name=status_name).first():
            db.session.add(OrderStatuses(name=status_name))

    db.session.commit()



app = create_app()

app.secret_key = os.getenv("FLASK_SECRET", "super-secret-change-me")
# app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# SQLAlchemy + Migrate
# db.init_app(app)

# from .models import Users, Roles, Products, Characteristics, ProductCharacteristics, Carts, CartItems, Favorites, Orders, OrderStatuses


# Flask-Admin
class AdminModelView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated

    def inaccessible_callback(self, name, **kwargs):
        return redirect(url_for("login", next=request.url))


with app.app_context():
    db.create_all()
    admin = Admin(app, name="Shop Admin")
    admin.add_view(AdminModelView(Users, db.session))
    admin.add_view(AdminModelView(Roles, db.session))
    admin.add_view(AdminModelView(Products, db.session))
    admin.add_view(AdminModelView(Characteristics, db.session))
    admin.add_view(AdminModelView(ProductCharacteristics, db.session))
    admin.add_view(AdminModelView(Carts, db.session))
    admin.add_view(AdminModelView(CartItems, db.session))
    admin.add_view(AdminModelView(Favorites, db.session))
    admin.add_view(AdminModelView(Orders, db.session))
    admin.add_view(AdminModelView(OrderStatuses, db.session))

migrate = Migrate(app, db)

# Login
login_manager = LoginManager(app)
login_manager.login_view = "login"


# UserMixin обертка
class AuthUser(UserMixin):
    def __init__(self, user):
        self.id = str(user.id)
        self.username = user.username
        self.email = user.email
        self.role_name = getattr(user.role, "name", None)
        self._row = user


@login_manager.user_loader
def load_user(user_id):
    user = Users.query.get(int(user_id))
    return AuthUser(user) if user else None


@app.route("/login", methods=["GET", "POST"])
def login():
    next_url = request.args.get("next")
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = Users.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(AuthUser(user))
            sync_session_cart_from_db(user.id)   # <-- ВАЖНО
            return redirect(next_url or url_for("index"))
        else:
            flash("Неверный email или пароль")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.pop("cart", None)
    session.modified = True
    logout_user()
    return redirect(url_for("index"))



# Создание админа (выполнять вручную)
def create_admin():
    admin_role = Roles.query.filter_by(name="admin").first()
    if not admin_role:
        admin_role = Roles(name="admin")
        db.session.add(admin_role)
        db.session.commit()
    admin_user = Users.query.filter_by(email=os.getenv("ADMIN_EMAIL")).first()
    if not admin_user:
        admin_user = Users(
            username=os.getenv("ADMIN_USERNAME"),
            email=os.getenv("ADMIN_EMAIL"),
            role_id=admin_role.id,
        )
        admin_user.set_password(os.getenv("ADMIN_PASSWORD"))
        db.session.add(admin_user)
        db.session.commit()
        print(f"Created admin {admin_user.email}")

def calc_cart_total(cart: Carts) -> Decimal:
    total = Decimal("0.00")
    for it in cart.cart_items:
        total += Decimal(str(it.product.price)) * int(it.quantity)
    return total


def get_or_create_db_cart(user_id: int):
    cart = Carts.query.filter_by(user_id=user_id, is_active=True).first()
    if not cart:
        cart = Carts(user_id=user_id, is_active=True)
        db.session.add(cart)
        db.session.commit()
    return cart


def cart_count():
    cart = session.get("cart", {})
    return sum(int(qty) for qty in cart.values())

@app.context_processor
def inject_cart_count():
    return {"cart_count": cart_count()}

class CartItemDTO:
    def __init__(self, product, qty: int):
        self.product = product
        self.qty = qty

    @property
    def sum(self):
        return (self.product.price or 0) * self.qty


class CartDTO:
    def __init__(self):
        self.items = {}  # pid -> CartItemDTO

    def total_sum(self):
        return sum(item.sum for item in self.items.values())


@app.route("/admin")
@login_required
def admin_index_redirect():
    # Flask-Admin живёт на /admin/, поэтому редиректим туда
    return redirect("/admin/")

@app.before_request
def protect_admin():
    if request.path.startswith("/admin") and not current_user.is_authenticated:
        return redirect(url_for("login", next=request.url))

def sync_session_cart_from_db(user_id: int):
    """
    Загружает корзину пользователя из БД в session["cart"].
    НЕ трогает БД.
    """
    cart_db = Carts.query.filter_by(user_id=user_id).first()
    new_cart = {}

    if cart_db:
        items = CartItems.query.filter_by(cart_id=cart_db.id).all()
        for it in items:
            # предполагаем поля: product_id и quantity
            new_cart[str(it.product_id)] = int(it.quantity)

    session["cart"] = new_cart
    session.modified = True


def get_cart():
    cart = CartDTO()

    for pid, qty in session.get("cart", {}).items():
        product = Products.query.get(int(pid))
        if product:
            cart.items[int(pid)] = CartItemDTO(product, int(qty))

    return cart

@app.route("/checkout", methods=["POST"])
@login_required
def checkout():
    # берём активную корзину
    cart = get_or_create_db_cart(int(current_user.id))

    # подгрузи items (если lazy — можно и так, но надёжнее)
    items = CartItems.query.filter_by(cart_id=cart.id).all()
    if not items:
        flash("Корзина пуста")
        return redirect(url_for("cart"))

    # статус "Оплачен"
    paid_status = OrderStatuses.query.filter_by(name="Оплачен").first()
    if not paid_status:
        paid_status = OrderStatuses(name="Оплачен")
        db.session.add(paid_status)
        db.session.commit()

    # пересчёт суммы (через items)
    total = Decimal("0.00")
    for it in items:
        product = Products.query.get(it.product_id)
        total += Decimal(str(product.price)) * int(it.quantity)

    # создаём заказ
    order = Orders(
        user_id=int(current_user.id),
        cart_id=cart.id,
        status_id=paid_status.id,
        total_amount=total,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    db.session.add(order)

    # закрываем корзину (замораживаем содержимое заказа)
    cart.is_active = False
    cart.updated_at = datetime.utcnow()

    db.session.commit()

    # создаём новую активную корзину для дальнейших покупок
    new_cart = Carts(user_id=int(current_user.id), is_active=True)
    db.session.add(new_cart)
    db.session.commit()

    # очищаем session-корзину и (если используешь sync) подтягиваем пустую
    session.pop("cart", None)
    session.modified = True

    flash(f"Заказ №{order.id} оплачен!")
    return redirect(url_for("order_detail", order_id=order.id))


@app.route("/orders")
@login_required
def orders():
    orders = (
        Orders.query
        .filter_by(user_id=int(current_user.id))
        .order_by(Orders.created_at.desc())
        .all()
    )
    return render_template("orders.html", orders=orders)


@app.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = Orders.query.filter_by(id=order_id, user_id=int(current_user.id)).first_or_404()

    cart = Carts.query.get(order.cart_id)
    items = (
        CartItems.query
        .filter_by(cart_id=cart.id)
        .all()
    )

    return render_template("order_detail.html", order=order, cart=cart, items=items)


@app.route("/")
def index():
    return render_template("index.html", products=Products.query.all())


@app.route("/add/<int:pid>")
def add(pid):
    # 1) Всегда обновляем session (чтобы работало и без логина)
    cart_sess = session.get("cart", {})
    cart_sess[str(pid)] = cart_sess.get(str(pid), 0) + 1
    session["cart"] = cart_sess
    session.modified = True

    # 2) Если пользователь залогинен — пишем ещё и в БД
    if current_user.is_authenticated:
        db_cart = get_or_create_db_cart(int(current_user.id))

        item = CartItems.query.filter_by(cart_id=db_cart.id, product_id=pid).first()
        if not item:
            item = CartItems(cart_id=db_cart.id, product_id=pid, quantity=1)
            db.session.add(item)
        else:
            item.quantity += 1

        db.session.commit()

    return redirect(url_for("index"))



@app.route("/cart")
def cart():
    cart = get_cart()
    return render_template("cart.html", cart=cart)


@app.route("/remove/<int:pid>")
def remove(pid):
    # session
    cart_sess = session.get("cart", {})
    cart_sess.pop(str(pid), None)
    session["cart"] = cart_sess
    session.modified = True

    # db
    if current_user.is_authenticated:
        db_cart = Carts.query.filter_by(user_id=int(current_user.id)).first()
        if db_cart:
            item = CartItems.query.filter_by(cart_id=db_cart.id, product_id=pid).first()
            if item:
                db.session.delete(item)
                db.session.commit()

    return redirect(url_for("cart"))



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
