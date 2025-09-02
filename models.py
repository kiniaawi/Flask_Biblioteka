from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

db = SQLAlchemy()


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    first_name = db.Column(db.String(100))
    last_name = db.Column(db.String(100))
    address = db.Column(db.String(200))
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacje
    books_added = db.relationship('Book', backref='owner', lazy=True)
    borrows = db.relationship('Borrow', backref='user', lazy=True)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.username}>'


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    isbn = db.Column(db.String(13), unique=True, nullable=False)
    published_date = db.Column(db.Date, nullable=False)
    quantity = db.Column(db.Integer, default=1)
    image_url = db.Column(db.String(200))
    return_address = db.Column(db.String(200), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    borrows = db.relationship('Borrow', backref='book', lazy=True, cascade='all, delete-orphan')

    def is_available(self):
        # Sprawdź, czy książka jest dostępna (nie ma aktywnego wypożyczenia)
        active_borrow = Borrow.query.filter_by(book_id=self.id, return_date=None).first()
        return active_borrow is None

    def __repr__(self):
        return f'<Book {self.title}>'


class Borrow(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    book_id = db.Column(db.Integer, db.ForeignKey('book.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    borrow_date = db.Column(db.Date, default=datetime.utcnow)
    return_date = db.Column(db.Date)
    due_date = db.Column(db.Date, default=lambda: (datetime.utcnow() + timedelta(days=14)).date())

    def __repr__(self):
        return f'<Borrow {self.book_id} by user {self.user_id}>'