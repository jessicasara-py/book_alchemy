import os

from flask import Flask, render_template, request, redirect, url_for, flash
from data_models import db, Author, Book


app = Flask(__name__)

app.secret_key = "mein-geheimer-bibliotheksschluessel"

# Database configuration
basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = (
    f"sqlite:///{os.path.join(basedir, 'data/library.sqlite')}"
)


# Initialize database
db.init_app(app)


with app.app_context():
    db.create_all()


# Home route
@app.route("/")
def home():
    sort_by = request.args.get("sort", "title")
    search_query = request.args.get("search", "").strip()

    # Start with all books
    query = Book.query

    # Filter books by search term
    if search_query:
        query = query.filter(Book.title.ilike(f"%{search_query}%"))

    # Sort results
    if sort_by == "author":
        query = query.join(Author).order_by(Author.name.asc())
    else:
        query = query.order_by(Book.title.asc())

    books = query.all()

    return render_template(
        "home.html",
        books=books,
        sort_by=sort_by,
        search_query=search_query
    )


# Add author route
@app.route("/add_author", methods=["GET", "POST"])
def add_author():
    if request.method == "POST":
        name = request.form["name"]
        birth_date = request.form.get("birth_date") or None
        date_of_death = request.form.get("date_of_death") or None

        from datetime import date

        author = Author(
            name=name,
            birth_date=date.fromisoformat(birth_date) if birth_date else None,
            date_of_death=date.fromisoformat(date_of_death) if date_of_death else None
        )

        db.session.add(author)
        db.session.commit()

        return render_template(
            "add_author.html",
            success="Author successfully added!"
        )

    return render_template("add_author.html")


# Add book route
@app.route("/add_book", methods=["GET", "POST"])
def add_book():
    authors = Author.query.order_by(Author.name).all()

    if request.method == "POST":
        isbn = request.form["isbn"]

        # Prüfen, ob die ISBN bereits existiert
        existing_book = Book.query.filter_by(isbn=isbn).first()

        if existing_book:
            return render_template(
                "add_book.html",
                authors=authors,
                error="Diese ISBN ist bereits in deiner Bibliothek vorhanden!"
            )

        book = Book(
            isbn=isbn,
            title=request.form["title"],
            publication_year=int(request.form["publication_year"]),
            author_id=int(request.form["author_id"])
        )

        db.session.add(book)
        db.session.commit()

        return render_template(
            "add_book.html",
            authors=authors,
            success="Book successfully added!"
        )

    return render_template("add_book.html", authors=authors)


# Delete book route
@app.route("/book/<int:book_id>/delete", methods=["POST"])
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)

    author = book.author

    db.session.delete(book)
    db.session.commit()

    # Autor löschen, falls er keine Bücher mehr hat
    if not author.books:
        db.session.delete(author)
        db.session.commit()

    flash("Book successfully deleted!", "success")

    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run("127.0.0.1", port=3000, debug=True)