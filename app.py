from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from models import db, User, Book, Borrow
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'production-key'

# Konfiguracja bazy danych
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'library.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Inicjalizacja bazy danych
db.init_app(app)

# Konfiguracja Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# Utworzenie tabel w bazie danych i domyślnego administratora
with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        admin = User(username='admin', email='admin@library.com', is_admin=True,
                     first_name='Admin', last_name='System', address='Biblioteka Główna')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()


# Strona logowania
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('index'))
        else:
            flash('Nieprawidłowa nazwa użytkownika lub hasło', 'danger')

    return render_template('login.html')


# Strona rejestracji
@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        confirm_password = request.form['confirm_password']
        first_name = request.form['first_name']
        last_name = request.form['last_name']
        address = request.form['address']

        if password != confirm_password:
            flash('Hasła nie są identyczne', 'danger')
            return render_template('register.html')

        if User.query.filter_by(username=username).first():
            flash('Nazwa użytkownika jest już zajęta', 'danger')
            return render_template('register.html')

        if User.query.filter_by(email=email).first():
            flash('Email jest już zarejestrowany', 'danger')
            return render_template('register.html')

        new_user = User(username=username, email=email,
                        first_name=first_name, last_name=last_name, address=address)
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash('Rejestracja zakończona sukcesem. Możesz się teraz zalogować.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


# Wylogowanie
@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# Strona główna
@app.route('/')
@login_required
def index():
    try:
        stats = {
            'total_books': Book.query.count(),
            'total_users': User.query.count(),
            'borrowed_books': Borrow.query.filter_by(return_date=None).count(),
            'overdue_books': Borrow.query.filter(
                Borrow.return_date.is_(None),
                Borrow.due_date < datetime.now().date()
            ).count()
        }
        return render_template('index.html', stats=stats)
    except Exception as e:
        flash(f'Błąd podczas ładowania statystyk: {str(e)}', 'danger')
        return render_template('index.html', stats={})


# Lista książek
@app.route('/books')
@login_required
def books():
    try:
        books_list = Book.query.all()
        return render_template('books.html', books=books_list)
    except Exception as e:
        flash(f'Błąd podczas ładowania książek: {str(e)}', 'danger')
        return render_template('books.html', books=[])


# Dodawanie książki
@app.route('/add_book', methods=['GET', 'POST'])
@login_required
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        isbn = request.form['isbn']
        published_date = datetime.strptime(request.form['published_date'], '%Y-%m-%d').date()
        image_url = request.form.get('image_url', '')
        return_address = request.form['return_address']

        # Sprawdź, czy ISBN już istnieje
        if Book.query.filter_by(isbn=isbn).first():
            flash('Książka o podanym ISBN już istnieje w systemie!', 'danger')
            return render_template('add_book.html')

        new_book = Book(
            title=title,
            author=author,
            isbn=isbn,
            published_date=published_date,
            image_url=image_url,
            return_address=return_address,
            owner_id=current_user.id
        )

        db.session.add(new_book)
        db.session.commit()

        flash('Książka została dodana pomyślnie!', 'success')
        return redirect(url_for('books'))

    return render_template('add_book.html')


# Wypożyczanie książki
@app.route('/borrow/<int:book_id>', methods=['POST'])
@login_required
def borrow_book(book_id):
    book = Book.query.get_or_404(book_id)

    if not book.is_available():
        flash('Książka jest już wypożyczona!', 'danger')
        return redirect(url_for('books'))

    # Sprawdź, czy użytkownik nie wypożycza sam sobie
    if book.owner_id == current_user.id:
        flash('Nie możesz wypożyczyć swojej własnej książki!', 'danger')
        return redirect(url_for('books'))

    # Utwórz wypożyczenie
    new_borrow = Borrow(book_id=book_id, user_id=current_user.id)
    db.session.add(new_borrow)
    db.session.commit()

    flash(f'Wypożyczyłeś książkę: {book.title}. Adres zwrotu: {book.return_address}', 'success')
    return redirect(url_for('books'))


# Zwrot książki
@app.route('/return/<int:borrow_id>', methods=['POST'])
@login_required
def return_book(borrow_id):
    borrow = Borrow.query.get_or_404(borrow_id)

    # Tylko użytkownik, który wypożyczył, lub admin może zwrócić
    if borrow.user_id != current_user.id and not current_user.is_admin:
        flash('Nie masz uprawnień do zwrotu tej książki!', 'danger')
        return redirect(url_for('index'))

    borrow.return_date = datetime.utcnow().date()
    db.session.commit()

    flash('Książka została zwrócona!', 'success')
    return redirect(url_for('my_borrows'))


# Lista użytkowników
@app.route('/users')
@login_required
def users():
    users_list = User.query.all()
    return render_template('users.html', users=users_list)


# Profil użytkownika
@app.route('/user/<int:user_id>')
@login_required
def user_profile(user_id):
    user = User.query.get_or_404(user_id)
    books = Book.query.filter_by(owner_id=user.id).all()
    return render_template('user_profile.html', user=user, books=books)

@app.context_processor
def inject_current_date():
    return {'current_date': datetime.now().date()}


# Moje książki - strona gdzie użytkownik widzi kto wypożyczył jego książki
@app.route('/my_books')
@login_required
def my_books():
    try:
        # Pobierz książki użytkownika
        user_books = Book.query.filter_by(owner_id=current_user.id).all()

        # Dla każdej książki pobierz aktywne wypożyczenia
        books_with_borrows = []
        for book in user_books:
            active_borrows = Borrow.query.filter_by(book_id=book.id, return_date=None).all()
            for borrow in active_borrows:
                borrower = User.query.get(borrow.user_id)
                books_with_borrows.append({
                    'book': book,
                    'borrow': borrow,
                    'borrower': borrower
                })

        # Pobierz historię wypożyczeń (zwrócone książki)
        returned_borrows = []
        for book in user_books:
            returned = Borrow.query.filter(
                Borrow.book_id == book.id,
                Borrow.return_date.isnot(None)
            ).all()
            for borrow in returned:
                borrower = User.query.get(borrow.user_id)
                returned_borrows.append({
                    'book': book,
                    'borrow': borrow,
                    'borrower': borrower
                })

        return render_template('my_books.html',
                               user_books=user_books,
                               books_with_borrows=books_with_borrows,
                               returned_borrows=returned_borrows,
                               current_date=datetime.now().date())
    except Exception as e:
        flash(f'Błąd podczas ładowania danych: {str(e)}', 'danger')
        return render_template('my_books.html', books_with_borrows=[], returned_borrows=[])


@app.route('/edit_book/<int:book_id>', methods=['GET', 'POST'])
@login_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)

    # Sprawdź, czy użytkownik jest właścicielem książki (używając owner_id zamiast added_by)
    if book.owner_id != current_user.id:
        flash('Nie masz uprawnień do edycji tej książki!', 'danger')
        return redirect(url_for('my_books'))

    if request.method == 'POST':
        book.title = request.form['title']
        book.author = request.form['author']
        book.isbn = request.form['isbn']
        book.published_date = datetime.strptime(request.form['published_date'], '%Y-%m-%d').date()
        book.quantity = int(request.form['quantity'])
        book.return_address = request.form['return_address']

        db.session.commit()
        flash('Książka została zaktualizowana!', 'success')
        return redirect(url_for('my_books'))

    return render_template('edit_book.html', book=book)


@app.route('/delete_book/<int:book_id>', methods=['POST'])
@login_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)

    # Sprawdź, czy użytkownik jest właścicielem książki (używając owner_id zamiast added_by)
    if book.owner_id != current_user.id:
        flash('Nie masz uprawnień do usunięcia tej książki!', 'danger')
        return redirect(url_for('my_books'))

    # Sprawdź, czy książka nie jest aktualnie wypożyczona
    active_borrows = Borrow.query.filter_by(book_id=book.id, return_date=None).count()
    if active_borrows > 0:
        flash('Nie można usunąć książki, która jest aktualnie wypożyczona!', 'danger')
        return redirect(url_for('my_books'))

    db.session.delete(book)
    db.session.commit()
    flash('Książka została usunięta!', 'success')
    return redirect(url_for('my_books'))

# Moje wypożyczenia
@app.route('/my_borrows')
@login_required
def my_borrows():
    try:
        # Pobierz aktywne wypożyczenia użytkownika (te, które nie zostały zwrócone)
        active_borrows = Borrow.query.filter_by(user_id=current_user.id, return_date=None).all()

        # Pobierz historię wypożyczeń (zwrócone książki)
        borrow_history = Borrow.query.filter(
            Borrow.user_id == current_user.id,
            Borrow.return_date.isnot(None)
        ).all()

        return render_template('my_borrows.html',
                               active_borrows=active_borrows,
                               borrow_history=borrow_history)
    except Exception as e:
        flash(f'Błąd podczas ładowania wypożyczeń: {str(e)}', 'danger')
        return render_template('my_borrows.html', active_borrows=[], borrow_history=[])

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')

# Obsługa błędów
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500