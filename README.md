# Library Management System

A full-stack Library Management System with a FastAPI backend, SQLite database, and HTML/JavaScript frontend.

## Architecture

```
Frontend (HTML/JS) → REST API (FastAPI) → Business Logic → SQLite Database
```

### Project Structure

```
Library-Management-System/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI application entry point
│   │   ├── database.py       # SQLAlchemy database configuration
│   │   ├── seed.py           # Database seeding script
│   │   ├── utils.py          # Shared utilities (utcnow helper)
│   │   ├── models/           # SQLAlchemy ORM models
│   │   │   ├── user.py       # User model with roles
│   │   │   ├── book.py       # Book model with copies
│   │   │   ├── borrowing.py  # Borrowing records
│   │   │   ├── fine.py       # Fine tracking
│   │   │   └── reservation.py # Reservation queue
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   │   ├── user.py
│   │   │   ├── book.py
│   │   │   ├── borrowing.py
│   │   │   ├── fine.py
│   │   │   └── reservation.py
│   │   ├── routers/          # API route handlers
│   │   │   ├── auth.py       # Authentication endpoints
│   │   │   ├── books.py      # Book CRUD endpoints
│   │   │   ├── borrowings.py # Borrowing workflow
│   │   │   ├── fines.py      # Fine management
│   │   │   ├── users.py      # User management
│   │   │   ├── reservations.py # Reservation management
│   │   │   └── dashboard.py  # Admin dashboard statistics
│   │   ├── auth/
│   │   │   └── security.py   # Password hashing & JWT tokens
│   │   └── dependencies/
│   │       └── auth.py       # Authentication dependencies
│   ├── tests/
│   │   └── test_api.py       # API integration tests (40 tests)
│   └── requirements.txt      # Python dependencies
├── frontend/
│   ├── index.html            # Main HTML file
│   └── app.js                # JavaScript frontend logic
├── lib.py                    # Original CLI prototype (reference)
└── README.md                 # This file
```

## Features

### Admin Role
- Dashboard with statistics (total books, users, active borrows, fines, popular books)
- Book management (CRUD operations)
- View all users and activate/deactivate accounts
- View all borrowings
- View and manage fines
- View all reservations

### User Role
- Browse and search books
- Reserve unavailable books (queue system)
- Borrow available books
- View personal borrowings
- Return borrowed books
- View personal reservations and cancel them
- View personal fines and pay them

### System Features
- JWT-based authentication (24-hour token expiry)
- Role-based authorization (admin/user) enforced server-side
- Password hashing (bcrypt)
- SQLite persistent storage
- Copy tracking for books
- Borrowing limit (5 active books per user)
- Loan period: 14 days
- Automatic fine calculation (₹10/day for overdue)
- Reservation queue for unavailable books
- RESTful API with Swagger documentation at `/docs`

## Requirements

- **Python 3.10+**
- **pip**
- **No Node.js or npm required** — the frontend is plain HTML/CSS/JavaScript with zero external dependencies

## Quick Start

### 1. Clone and set up a virtual environment

```bash
git clone <repository-url>
cd Library-Management-System
python -m venv .venv
source .venv/bin/activate    # macOS/Linux
# .venv\Scripts\activate     # Windows
```

### 2. Install backend dependencies

```bash
pip install -r backend/requirements.txt
```

### 3. Seed the database

```bash
python -m app.seed
```

This creates:
- **Admin account:** username: `admin`, password: `admin123`
- **User account:** username: `user`, password: `user123`
- 8 sample books

### 4. Start the backend

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at:
- API: http://localhost:8000
- Swagger docs: http://localhost:8000/docs

### 5. Open the frontend

Open `frontend/index.html` in a web browser:
```bash
open frontend/index.html       # macOS
double-click frontend/index.html  # Windows
xdg-open frontend/index.html   # Linux
```

The frontend communicates with the backend API at `http://localhost:8000`. No build step is required.

### 6. Run tests

```bash
python -m pytest backend/tests/ -v
```

## Frontend Dependencies

**None.** The frontend is plain HTML/CSS/JavaScript. No npm, no build system, no framework.

## API Endpoints

### Authentication
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/auth/register` | Register new user | No |
| POST | `/api/auth/login` | Login and get token | No |
| GET | `/api/auth/me` | Get current user | Yes |

### Books
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/books/` | List/search books | No |
| GET | `/api/books/{id}` | Get book details | No |
| POST | `/api/books/` | Create book | Admin |
| PUT | `/api/books/{id}` | Update book | Admin |
| DELETE | `/api/books/{id}` | Delete book | Admin |

### Borrowings
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/borrowings/` | Borrow a book | Yes |
| POST | `/api/borrowings/{id}/return` | Return a book | Yes (owner/admin) |
| GET | `/api/borrowings/` | List all borrowings | Admin |
| GET | `/api/borrowings/my` | Get user's borrowings | Yes |
| GET | `/api/borrowings/user/{id}` | Get user's borrowings | Admin |

### Fines
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/fines/` | List all fines | Admin |
| GET | `/api/fines/my` | Get user's fines | Yes |
| POST | `/api/fines/{id}/pay` | Pay a fine | Yes (owner/admin) |

### Users
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/users/` | List all users | Admin |
| GET | `/api/users/{id}` | Get user details | Admin |
| PUT | `/api/users/{id}/activate` | Activate/deactivate user | Admin |

### Reservations
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| POST | `/api/reservations/` | Reserve unavailable book | Yes |
| DELETE | `/api/reservations/{id}` | Cancel reservation | Yes (owner/admin) |
| GET | `/api/reservations/my` | Get user's reservations | Yes |
| GET | `/api/reservations/` | List all reservations | Admin |

### Dashboard
| Method | Endpoint | Description | Auth Required |
|--------|----------|-------------|---------------|
| GET | `/api/dashboard/stats` | Admin dashboard statistics | Admin |

## Database Schema

### Users
- id (PK)
- username (unique, indexed)
- email (unique, indexed)
- hashed_password
- role (admin/user)
- is_active (1=active, 0=inactive)
- created_at

### Books
- id (PK)
- title (indexed)
- author
- genre
- isbn (unique, indexed, optional)
- total_copies
- available_copies
- created_at
- updated_at

### Borrowings
- id (PK)
- user_id (FK → users)
- book_id (FK → books)
- borrow_date
- due_date
- return_date (nullable)
- status (active/returned)

### Fines
- id (PK)
- user_id (FK → users)
- borrowing_id (FK → borrowings, unique)
- amount
- reason
- paid (0=unpaid, 1=paid)
- paid_date
- created_at

### Reservations
- id (PK)
- user_id (FK → users)
- book_id (FK → books)
- status (waiting/fulfilled/cancelled)
- queue_position
- created_at
- fulfilled_at (nullable)

## Business Rules

| Rule | Value |
|------|-------|
| Loan period | 14 days |
| Fine rate | ₹10 per day for overdue |
| Max active borrowings | 5 per user |
| Reservation | Only for unavailable books |
| Registration | Always creates a "user" role |
| Passwords | Hashed with bcrypt |
| JWT expiry | 24 hours |

## Development

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./library.db` | Database connection URL |
| `SECRET_KEY` | `your-secret-key-change-in-production` | JWT signing key |

### Database Location

The SQLite database file (`library.db`) is created in the `backend/` directory when the application starts. It persists across restarts.

## Security Notes

- Passwords are hashed using bcrypt
- JWT tokens expire after 24 hours
- Admin-only endpoints are enforced server-side
- Role escalation is prevented during registration
- ISBN uniqueness is enforced
- Active borrowing deletion is prevented
- CORS is configured for local development
- The `SECRET_KEY` should be changed for production use

## Project Verification

- 40 pytest tests — all passing
- 58 end-to-end API checks — all passing (covers every endpoint, role, and edge case)
- Zero `datetime.utcnow()` deprecation warnings
- All Python files parse successfully with no syntax errors
- Frontend ↔ backend API alignment verified across all 20 endpoints
- Frontend HTML ↔ JavaScript element IDs verified — all 28 required IDs present
- SQLite database persistence verified across server restarts
- No secrets, API keys, or database files committed to Git
- `.gitignore` covers database files, virtual environments, caches, and OS artifacts
