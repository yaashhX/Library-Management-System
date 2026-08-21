from app.database import SessionLocal, init_db
from app.models.user import User
from app.models.book import Book
from app.auth.security import get_password_hash


def seed_database():
    init_db()
    db = SessionLocal()

    try:
        # Check if data already exists
        existing_users = db.query(User).count()
        if existing_users > 0:
            print("Database already seeded.")
            return

        # Create admin user
        admin = User(
            username="admin",
            email="admin@library.com",
            hashed_password=get_password_hash("admin123"),
            role="admin",
        )
        db.add(admin)

        # Create regular user
        user = User(
            username="user",
            email="user@library.com",
            hashed_password=get_password_hash("user123"),
            role="user",
        )
        db.add(user)

        # Create sample books
        sample_books = [
            Book(
                title="The Great Gatsby",
                author="F. Scott Fitzgerald",
                genre="Fiction",
                isbn="978-0743273565",
                total_copies=5,
                available_copies=5,
            ),
            Book(
                title="To Kill a Mockingbird",
                author="Harper Lee",
                genre="Fiction",
                isbn="978-0061120084",
                total_copies=3,
                available_copies=3,
            ),
            Book(
                title="1984",
                author="George Orwell",
                genre="Dystopian",
                isbn="978-0451524935",
                total_copies=4,
                available_copies=4,
            ),
            Book(
                title="Pride and Prejudice",
                author="Jane Austen",
                genre="Romance",
                isbn="978-0141439518",
                total_copies=2,
                available_copies=2,
            ),
            Book(
                title="The Catcher in the Rye",
                author="J.D. Salinger",
                genre="Fiction",
                isbn="978-0316769488",
                total_copies=3,
                available_copies=3,
            ),
            Book(
                title="Introduction to Algorithms",
                author="Thomas H. Cormen",
                genre="Computer Science",
                isbn="978-0262033848",
                total_copies=2,
                available_copies=2,
            ),
            Book(
                title="Clean Code",
                author="Robert C. Martin",
                genre="Computer Science",
                isbn="978-0132350884",
                total_copies=3,
                available_copies=3,
            ),
            Book(
                title="The Hobbit",
                author="J.R.R. Tolkien",
                genre="Fantasy",
                isbn="978-0547928227",
                total_copies=4,
                available_copies=4,
            ),
        ]

        for book in sample_books:
            db.add(book)

        db.commit()
        print("Database seeded successfully!")
        print("Admin: username='admin', password='admin123'")
        print("User: username='user', password='user123'")

    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
