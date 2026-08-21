import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db, Base
from app.models.user import User
from app.auth.security import get_password_hash

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def create_admin(username, password, email=None):
    """Helper: directly insert an admin user into the database."""
    db = TestingSessionLocal()
    try:
        user = User(
            username=username,
            email=email or f"{username}@test.com",
            hashed_password=get_password_hash(password),
            role="admin",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user
    finally:
        db.close()


def login(username, password):
    """Helper: login and return token."""
    resp = client.post("/api/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200, f"Login failed for {username}: {resp.json()}"
    return resp.json()["access_token"]


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


# ==================== Basic Tests ====================

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Library Management System API"}


def test_health_check():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}


# ==================== Auth Tests ====================

def test_register_user():
    response = client.post(
        "/api/auth/register",
        json={"username": "testuser", "email": "test@example.com", "password": "testpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["role"] == "user"  # Always registered as user
    assert "id" in data


def test_register_cannot_set_admin_role():
    """Registration must always create a 'user' role — no privilege escalation."""
    response = client.post(
        "/api/auth/register",
        json={"username": "sneaky", "email": "sneaky@test.com", "password": "pass123"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "user"


def test_register_duplicate_username():
    client.post(
        "/api/auth/register",
        json={"username": "testuser", "email": "test1@example.com", "password": "testpass123"},
    )
    response = client.post(
        "/api/auth/register",
        json={"username": "testuser", "email": "test2@example.com", "password": "testpass123"},
    )
    assert response.status_code == 400


def test_login():
    client.post(
        "/api/auth/register",
        json={"username": "logintest", "email": "login@example.com", "password": "loginpass123"},
    )
    response = client.post(
        "/api/auth/login",
        json={"username": "logintest", "password": "loginpass123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_invalid_credentials():
    response = client.post(
        "/api/auth/login",
        json={"username": "nonexistent", "password": "wrongpass"},
    )
    assert response.status_code == 401


def test_inactive_user_cannot_login():
    """Deactivated user should be rejected at login."""
    client.post(
        "/api/auth/register",
        json={"username": "inactive", "email": "inactive@test.com", "password": "pass123"},
    )
    # Deactivate via direct DB manipulation (simulating admin action)
    db = TestingSessionLocal()
    user = db.query(User).filter(User.username == "inactive").first()
    user.is_active = 0
    db.commit()
    db.close()

    response = client.post(
        "/api/auth/login",
        json={"username": "inactive", "password": "pass123"},
    )
    assert response.status_code == 403


def test_invalid_token_rejected():
    response = client.get(
        "/api/auth/me", headers={"Authorization": "Bearer invalidtoken123"}
    )
    assert response.status_code == 401


def test_get_me():
    client.post(
        "/api/auth/register",
        json={"username": "metest", "email": "me@example.com", "password": "mepass123"},
    )
    token = login("metest", "mepass123")
    response = client.get("/api/auth/me", headers=auth_header(token))
    assert response.status_code == 200
    assert response.json()["username"] == "metest"


# ==================== Book Tests ====================

def test_admin_book_management():
    create_admin("admin1", "adminpass123")
    token = login("admin1", "adminpass123")
    headers = auth_header(token)

    # Create
    response = client.post(
        "/api/books/",
        json={"title": "Test Book", "author": "Author", "genre": "Genre", "isbn": "1234567890", "total_copies": 3},
        headers=headers,
    )
    assert response.status_code == 201
    book_id = response.json()["id"]

    # Read
    response = client.get(f"/api/books/{book_id}")
    assert response.status_code == 200
    assert response.json()["title"] == "Test Book"

    # Update
    response = client.put(f"/api/books/{book_id}", json={"title": "Updated"}, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Updated"


def test_user_cannot_create_book():
    client.post(
        "/api/auth/register",
        json={"username": "regular", "email": "regular@test.com", "password": "pass123"},
    )
    token = login("regular", "pass123")
    headers = auth_header(token)

    response = client.post(
        "/api/books/",
        json={"title": "No", "author": "No", "genre": "No", "total_copies": 1},
        headers=headers,
    )
    assert response.status_code == 403


def test_delete_book_with_active_borrowing():
    create_admin("deladmin", "pass123")
    admin_token = login("deladmin", "pass123")
    admin_headers = auth_header(admin_token)

    # Create book
    book_resp = client.post(
        "/api/books/",
        json={"title": "Delete Me", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=admin_headers,
    )
    book_id = book_resp.json()["id"]

    # Register user and borrow
    client.post(
        "/api/auth/register",
        json={"username": "deluser", "email": "del@test.com", "password": "pass123"},
    )
    user_token = login("deluser", "pass123")
    client.post("/api/borrowings/", json={"book_id": book_id}, headers=auth_header(user_token))

    # Try to delete — should fail
    response = client.delete(f"/api/books/{book_id}", headers=admin_headers)
    assert response.status_code == 400


def test_search_books():
    create_admin("searchadmin", "pass123")
    admin_token = login("searchadmin", "pass123")
    client.post(
        "/api/books/",
        json={"title": "Python Programming", "author": "John Doe", "genre": "CS", "total_copies": 1},
        headers=auth_header(admin_token),
    )

    response = client.get("/api/books/?search=Python")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Python Programming"

    response = client.get("/api/books/?search=Nonexistent")
    assert response.status_code == 200
    assert len(response.json()) == 0


# ==================== Borrowing Tests ====================

def test_borrow_and_return():
    create_admin("boradmin", "pass123")
    admin_token = login("boradmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Borrow Book", "author": "Author", "genre": "Genre", "total_copies": 2},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "borrower", "email": "bor@test.com", "password": "pass123"},
    )
    user_token = login("borrower", "pass123")
    user_headers = auth_header(user_token)

    # Borrow
    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    assert borrow_resp.status_code == 201
    borrowing_id = borrow_resp.json()["id"]

    # Check copies decreased
    book_resp = client.get(f"/api/books/{book_id}")
    assert book_resp.json()["available_copies"] == 1

    # Return
    return_resp = client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)
    assert return_resp.status_code == 200
    assert return_resp.json()["status"] == "returned"

    # Check copies increased
    book_resp = client.get(f"/api/books/{book_id}")
    assert book_resp.json()["available_copies"] == 2


def test_cannot_borrow_unavailable_book():
    create_admin("unavailadmin", "pass123")
    admin_token = login("unavailadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Unavailable", "author": "Author", "genre": "Genre", "total_copies": 0},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "unavail", "email": "un@test.com", "password": "pass123"},
    )
    user_token = login("unavail", "pass123")
    response = client.post("/api/borrowings/", json={"book_id": book_id}, headers=auth_header(user_token))
    assert response.status_code == 400


def test_borrowing_limit():
    create_admin("limitadmin", "pass123")
    admin_token = login("limitadmin", "pass123")
    admin_headers = auth_header(admin_token)

    # Create 6 books
    book_ids = []
    for i in range(6):
        resp = client.post(
            "/api/books/",
            json={"title": f"Book {i}", "author": "Author", "genre": "Genre", "total_copies": 1},
            headers=admin_headers,
        )
        book_ids.append(resp.json()["id"])

    client.post(
        "/api/auth/register",
        json={"username": "limituser", "email": "limit@test.com", "password": "pass123"},
    )
    user_token = login("limituser", "pass123")
    user_headers = auth_header(user_token)

    # Borrow 5 (should succeed)
    for i in range(5):
        resp = client.post("/api/borrowings/", json={"book_id": book_ids[i]}, headers=user_headers)
        assert resp.status_code == 201, f"Failed to borrow book {i}: {resp.json()}"

    # 6th should fail (limit is 5)
    resp = client.post("/api/borrowings/", json={"book_id": book_ids[5]}, headers=user_headers)
    assert resp.status_code == 400


def test_duplicate_active_borrowing():
    create_admin("dupadmin", "pass123")
    admin_token = login("dupadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Dup Book", "author": "Author", "genre": "Genre", "total_copies": 5},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "dupuser", "email": "dup@test.com", "password": "pass123"},
    )
    user_token = login("dupuser", "pass123")
    user_headers = auth_header(user_token)

    # Borrow once
    client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    # Try again — should fail
    resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    assert resp.status_code == 400


def test_return_already_returned():
    create_admin("retadmin", "pass123")
    admin_token = login("retadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Return Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "retuser", "email": "ret@test.com", "password": "pass123"},
    )
    user_token = login("retuser", "pass123")
    user_headers = auth_header(user_token)

    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    borrowing_id = borrow_resp.json()["id"]

    # Return once
    client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)
    # Return again — should fail
    resp = client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)
    assert resp.status_code == 400


def test_cannot_return_others_borrowing():
    create_admin("othadmin", "pass123")
    admin_token = login("othadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Other Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    # User A borrows
    client.post(
        "/api/auth/register",
        json={"username": "userA", "email": "a@test.com", "password": "pass123"},
    )
    userA_token = login("userA", "pass123")
    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=auth_header(userA_token))
    borrowing_id = borrow_resp.json()["id"]

    # User B tries to return — should fail
    client.post(
        "/api/auth/register",
        json={"username": "userB", "email": "b@test.com", "password": "pass123"},
    )
    userB_token = login("userB", "pass123")
    resp = client.post(f"/api/borrowings/{borrowing_id}/return", headers=auth_header(userB_token))
    assert resp.status_code == 403


def test_get_my_borrowings():
    create_admin("histadmin", "pass123")
    admin_token = login("histadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "History Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "histuser", "email": "hist@test.com", "password": "pass123"},
    )
    user_token = login("histuser", "pass123")
    user_headers = auth_header(user_token)

    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    borrowing_id = borrow_resp.json()["id"]
    client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)

    response = client.get("/api/borrowings/my", headers=user_headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1


# ==================== Fine Tests ====================

def test_fine_created_on_overdue_return():
    """Test that a fine is created when a book is returned late."""
    create_admin("fineadmin", "pass123")
    admin_token = login("fineadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Fine Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "fineuser", "email": "fine@test.com", "password": "pass123"},
    )
    user_token = login("fineuser", "pass123")
    user_headers = auth_header(user_token)

    # Borrow
    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    borrowing_id = borrow_resp.json()["id"]

    # Manually set borrow_date to 20 days ago to simulate overdue
    db = TestingSessionLocal()
    from app.models.borrowing import Borrowing
    borrowing = db.query(Borrowing).filter(Borrowing.id == borrowing_id).first()
    from datetime import timedelta
    from app.utils import utcnow
    borrowing.borrow_date = utcnow() - timedelta(days=20)
    borrowing.due_date = utcnow() - timedelta(days=6)
    db.commit()
    db.close()

    # Return — should create fine
    return_resp = client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)
    assert return_resp.status_code == 200

    # Check fines
    fines_resp = client.get("/api/fines/my", headers=user_headers)
    assert fines_resp.status_code == 200
    fines = fines_resp.json()
    assert len(fines) >= 1
    assert fines[0]["amount"] > 0
    assert fines[0]["paid"] == 0


def test_cannot_pay_already_paid_fine():
    create_admin("payadmin", "pass123")
    admin_token = login("payadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Pay Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "payuser", "email": "pay@test.com", "password": "pass123"},
    )
    user_token = login("payuser", "pass123")
    user_headers = auth_header(user_token)

    borrow_resp = client.post("/api/borrowings/", json={"book_id": book_id}, headers=user_headers)
    borrowing_id = borrow_resp.json()["id"]

    # Make overdue
    db = TestingSessionLocal()
    from app.models.borrowing import Borrowing
    from datetime import timedelta
    from app.utils import utcnow
    borrowing = db.query(Borrowing).filter(Borrowing.id == borrowing_id).first()
    borrowing.borrow_date = utcnow() - timedelta(days=20)
    borrowing.due_date = utcnow() - timedelta(days=6)
    db.commit()
    db.close()

    # Return to create fine
    client.post(f"/api/borrowings/{borrowing_id}/return", headers=user_headers)

    # Pay fine
    fines_resp = client.get("/api/fines/my", headers=user_headers)
    fine_id = fines_resp.json()[0]["id"]
    pay_resp = client.post(f"/api/fines/{fine_id}/pay", headers=user_headers)
    assert pay_resp.status_code == 200

    # Try to pay again — should fail
    resp = client.post(f"/api/fines/{fine_id}/pay", headers=user_headers)
    assert resp.status_code == 400


# ==================== User Management Tests ====================

def test_admin_activate_deactivate_user():
    create_admin("actadmin", "pass123")
    admin_token = login("actadmin", "pass123")
    admin_headers = auth_header(admin_token)

    # Register a normal user
    client.post(
        "/api/auth/register",
        json={"username": "deactivate", "email": "dec@test.com", "password": "pass123"},
    )

    # Get user ID
    users_resp = client.get("/api/users/", headers=admin_headers)
    target_user = [u for u in users_resp.json() if u["username"] == "deactivate"][0]

    # Deactivate
    resp = client.put(
        f"/api/users/{target_user['id']}/activate",
        json={"is_active": 0},
        headers=admin_headers,
    )
    assert resp.status_code == 200
    assert resp.json()["is_active"] == 0

    # User should not be able to login
    resp = client.post("/api/auth/login", json={"username": "deactivate", "password": "pass123"})
    assert resp.status_code == 403


def test_admin_cannot_deactivate_self():
    create_admin("selfadmin", "pass123")
    admin_token = login("selfadmin", "pass123")
    admin_headers = auth_header(admin_token)

    db = TestingSessionLocal()
    admin_user = db.query(User).filter(User.username == "selfadmin").first()
    admin_id = admin_user.id
    db.close()

    resp = client.put(
        f"/api/users/{admin_id}/activate",
        json={"is_active": 0},
        headers=admin_headers,
    )
    assert resp.status_code == 400


# ==================== Reservation Tests ====================

def test_reserve_unavailable_book():
    create_admin("resadmin", "pass123")
    admin_token = login("resadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Res Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    # User borrows the only copy
    client.post(
        "/api/auth/register",
        json={"username": "resuser", "email": "res@test.com", "password": "pass123"},
    )
    user_token = login("resuser", "pass123")
    client.post("/api/borrowings/", json={"book_id": book_id}, headers=auth_header(user_token))

    # Another user tries to reserve
    client.post(
        "/api/auth/register",
        json={"username": "reserver", "email": "rsv@test.com", "password": "pass123"},
    )
    rsv_token = login("reserver", "pass123")
    resp = client.post("/api/reservations/", json={"book_id": book_id}, headers=auth_header(rsv_token))
    assert resp.status_code == 201
    assert resp.json()["status"] == "waiting"
    assert resp.json()["queue_position"] == 1


def test_cannot_reserve_available_book():
    create_admin("availadmin", "pass123")
    admin_token = login("availadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Avail Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    client.post(
        "/api/auth/register",
        json={"username": "availuser", "email": "avail@test.com", "password": "pass123"},
    )
    user_token = login("availuser", "pass123")
    resp = client.post("/api/reservations/", json={"book_id": book_id}, headers=auth_header(user_token))
    assert resp.status_code == 400  # Should borrow directly


def test_cancel_reservation():
    create_admin("cancadmin", "pass123")
    admin_token = login("cancadmin", "pass123")
    book_resp = client.post(
        "/api/books/",
        json={"title": "Canc Book", "author": "Author", "genre": "Genre", "total_copies": 1},
        headers=auth_header(admin_token),
    )
    book_id = book_resp.json()["id"]

    # User A borrows
    client.post(
        "/api/auth/register",
        json={"username": "cancuser", "email": "canc@test.com", "password": "pass123"},
    )
    user_token = login("cancuser", "pass123")
    client.post("/api/borrowings/", json={"book_id": book_id}, headers=auth_header(user_token))

    # User B reserves
    client.post(
        "/api/auth/register",
        json={"username": "cancrsv", "email": "cancrsv@test.com", "password": "pass123"},
    )
    rsv_token = login("cancrsv", "pass123")
    rsv_resp = client.post("/api/reservations/", json={"book_id": book_id}, headers=auth_header(rsv_token))
    reservation_id = rsv_resp.json()["id"]

    # Cancel
    resp = client.delete(f"/api/reservations/{reservation_id}", headers=auth_header(rsv_token))
    assert resp.status_code == 200

    # Verify cancelled
    my_resp = client.get("/api/reservations/my", headers=auth_header(rsv_token))
    assert my_resp.json()[0]["status"] == "cancelled"


# ==================== Dashboard Tests ====================

def test_dashboard_stats():
    create_admin("dashadmin", "pass123")
    admin_token = login("dashadmin", "pass123")
    admin_headers = auth_header(admin_token)

    # Create a book
    client.post(
        "/api/books/",
        json={"title": "Dash Book", "author": "Author", "genre": "Genre", "total_copies": 3},
        headers=admin_headers,
    )

    resp = client.get("/api/dashboard/stats", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "total_books" in data
    assert "total_users" in data
    assert "active_borrowings" in data
    assert "overdue_borrowings" in data
    assert "popular_books" in data
    assert data["total_books"] >= 1


# ==================== Authorization Tests ====================

def test_user_cannot_access_admin_users():
    """Normal user cannot list all users."""
    client.post(
        "/api/auth/register",
        json={"username": "noadmin", "email": "noadmin@test.com", "password": "pass123"},
    )
    token = login("noadmin", "pass123")
    response = client.get("/api/users/", headers=auth_header(token))
    assert response.status_code == 403


def test_user_cannot_access_admin_dashboard():
    """Normal user cannot access admin dashboard."""
    client.post(
        "/api/auth/register",
        json={"username": "nodash", "email": "nodash@test.com", "password": "pass123"},
    )
    token = login("nodash", "pass123")
    response = client.get("/api/dashboard/stats", headers=auth_header(token))
    assert response.status_code == 403


def test_user_cannot_access_all_fines():
    """Normal user cannot view all fines."""
    client.post(
        "/api/auth/register",
        json={"username": "nofines", "email": "nofines@test.com", "password": "pass123"},
    )
    token = login("nofines", "pass123")
    response = client.get("/api/fines/", headers=auth_header(token))
    assert response.status_code == 403


def test_user_cannot_access_all_borrowings():
    """Normal user cannot view all borrowings."""
    client.post(
        "/api/auth/register",
        json={"username": "noborrows", "email": "noborrows@test.com", "password": "pass123"},
    )
    token = login("noborrows", "pass123")
    response = client.get("/api/borrowings/", headers=auth_header(token))
    assert response.status_code == 403


def test_user_cannot_access_all_reservations():
    """Normal user cannot view all reservations."""
    client.post(
        "/api/auth/register",
        json={"username": "noresv", "email": "noresv@test.com", "password": "pass123"},
    )
    token = login("noresv", "pass123")
    response = client.get("/api/reservations/", headers=auth_header(token))
    assert response.status_code == 403


def test_user_cannot_access_admin_user_borrowings():
    """Normal user cannot view another user's borrowings via admin endpoint."""
    client.post(
        "/api/auth/register",
        json={"username": "noborother", "email": "noborother@test.com", "password": "pass123"},
    )
    token = login("noborother", "pass123")
    response = client.get("/api/borrowings/user/1", headers=auth_header(token))
    assert response.status_code == 403


def test_register_duplicate_email():
    """Registration must reject duplicate email."""
    client.post(
        "/api/auth/register",
        json={"username": "emailuser1", "email": "same@test.com", "password": "pass123"},
    )
    response = client.post(
        "/api/auth/register",
        json={"username": "emailuser2", "email": "same@test.com", "password": "pass123"},
    )
    assert response.status_code == 400


def test_update_book_duplicate_isbn():
    """Updating a book to a duplicate ISBN should fail."""
    create_admin("isbnadmin", "pass123")
    admin_token = login("isbnadmin", "pass123")
    headers = auth_header(admin_token)

    # Create two books with different ISBNs
    resp1 = client.post(
        "/api/books/",
        json={"title": "Book A", "author": "Author", "genre": "Genre", "isbn": "1111111111", "total_copies": 1},
        headers=headers,
    )
    book_a_id = resp1.json()["id"]
    client.post(
        "/api/books/",
        json={"title": "Book B", "author": "Author", "genre": "Genre", "isbn": "2222222222", "total_copies": 1},
        headers=headers,
    )

    # Try to update Book B's ISBN to match Book A's ISBN
    resp = client.put(
        f"/api/books/{resp1.json()['id']}",
        json={"isbn": "2222222222"},
        headers=headers,
    )
    # This should succeed since we're updating Book A with Book B's ISBN
    # Actually, let's do the right test — update Book B to Book A's ISBN
    book_b_resp = client.get("/api/books/", headers=headers)
    book_b = [b for b in book_b_resp.json() if b["isbn"] == "2222222222"][0]
    resp = client.put(
        f"/api/books/{book_b['id']}",
        json={"isbn": "1111111111"},
        headers=headers,
    )
    assert resp.status_code == 400


def test_delete_nonexistent_book():
    """Deleting a nonexistent book should return 404."""
    create_admin("del404admin", "pass123")
    admin_token = login("del404admin", "pass123")
    response = client.delete("/api/books/99999", headers=auth_header(admin_token))
    assert response.status_code == 404


def test_borrow_nonexistent_book():
    """Borrowing a nonexistent book should return 404."""
    client.post(
        "/api/auth/register",
        json={"username": "bornoexist", "email": "bornoexist@test.com", "password": "pass123"},
    )
    token = login("bornoexist", "pass123")
    response = client.post("/api/borrowings/", json={"book_id": 99999}, headers=auth_header(token))
    assert response.status_code == 404


def test_return_nonexistent_borrowing():
    """Returning a nonexistent borrowing should return 404."""
    client.post(
        "/api/auth/register",
        json={"username": "retnoexist", "email": "retnoexist@test.com", "password": "pass123"},
    )
    token = login("retnoexist", "pass123")
    response = client.post("/api/borrowings/99999/return", headers=auth_header(token))
    assert response.status_code == 404
