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


class Config:
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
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
    Заполняем in-memory БД тестовыми данными
    """
    from models import (
        Roles,
        Users,
        Products,
        Characteristics,
        ProductCharacteristics,
        OrderStatuses,
    )

    # ===== Роли =====
    admin = Roles(name="admin")
    user = Roles(name="user")

    db.session.add_all([admin, user])
    db.session.commit()

    # ===== Пользователь =====
    u = Users(username="test", email="test@test.ru", role_id=user.id)
    u.set_password("123456")
    db.session.add(u)

    # ===== Товары =====
    jacket = Products(
        name="Куртка РГУ им. А.Н. Косыгина",
        price=6500,
        image_url="/static/images/1.jpg",
        stock=10,
        description="Официальная куртка",
    )

    tshirt = Products(
        name="Футболка РГУ",
        price=1500,
        image_url="/static/images/5.jpg",
        stock=25,
        description="Футболка с логотипом",
    )

    db.session.add_all(
        [
            jacket,
            tshirt,
            Products(
                name="Свитшот РГУ им. А.Н. Косыгина 1",
                price=2500,
                image_url="/static/images/2.jpg",
                stock=25,
                description="Классический свитшот с эмблемой университета. Удобная повседневная одежда для учебы и отдыха. Выполнен в корпоративных цветах университета.",
            ),
            Products(
                name="Свитшот РГУ им. А.Н. Косыгина 3",
                price=2500,
                image_url="/static/images/3.jpg",
                stock=25,
                description="Свитшот с минималистичным дизайном. Сдержанный стиль с небольшой эмблемой университета. Идеален для тех, кто предпочитает менее броский мерч.",
            ),
            Products(
                name="Футболка РГУ им. А.Н. Косыгина 1",
                price=1500,
                image_url="/static/images/4.jpg",
                stock=25,
                description="Базовая футболка с крупным логотипом университета. Изготовлена из качественного хлопка, подходит для повседневной носки и мероприятий университета.",
            ),
            Products(
                name="Футболка РГУ им. А.Н. Косыгина 2",
                price=1500,
                image_url="/static/images/6.jpg",
                stock=25,
                description="Футболка с контрастным дизайном. Содержит полное название университета и год основания. Отличный сувенир для абитуриентов и выпускников.",
            ),
        ]
    )
    db.session.commit()

    # ===== Характеристики =====
    material = Characteristics(name="Материал")
    color = Characteristics(name="Цвет")

    db.session.add_all([material, color])
    db.session.commit()

    db.session.add_all(
        [
            ProductCharacteristics(
                product_id=jacket.id, characteristic_id=material.id, value="Полиэстер"
            ),
            ProductCharacteristics(
                product_id=jacket.id, characteristic_id=color.id, value="Синий"
            ),
        ]
    )

    # ===== Статусы заказов =====
    statuses = [
        OrderStatuses(name="Новый"),
        OrderStatuses(name="Оплачен"),
        OrderStatuses(name="Отправлен"),
    ]

    db.session.add_all(statuses)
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
        return redirect(url_for("login"))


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
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = Users.query.filter_by(email=email).first()

        if user and user.check_password(password):
            login_user(AuthUser(user))
            return redirect(url_for("index"))
        else:
            flash("Неверный email или пароль")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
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


def get_cart():
    cart = Carts()
    for pid, qty in session.get("cart", {}).items():
        cart.items[int(pid)] = CartItems(Products[int(pid)], qty)
    return cart


@app.route("/")
def index():
    return render_template("index.html", products=Products.query.all())


@app.route("/add/<int:pid>")
def add(pid):
    cart = session.get("cart", {})
    cart[str(pid)] = cart.get(str(pid), 0) + 1
    session["cart"] = cart
    return redirect(url_for("index"))


@app.route("/cart")
def cart():
    cart = get_cart()
    return render_template("cart.html", cart=cart)


@app.route("/remove/<int:pid>")
def remove(pid):
    session["cart"].pop(str(pid), None)
    return redirect(url_for("cart"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
