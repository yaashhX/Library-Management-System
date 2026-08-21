import pwinput
from datetime import datetime, timedelta

books = []
fines = {}
lib_students = []
reserved_books_id = []

def authenticate_user():
    p = "i-forgot9"
    while True:
        px = pwinput.pwinput(prompt="Enter the password: ",mask="*")
        if p == px:
            display_menu()
            break
        else:
            print("Enter the Correct Password")
        
def add_book():
    book_id = input("Enter the book ID: ")
    book_title = input("Enter the book title: ")
    book_author = input("Enter the name of author: ")
    book_genre = input("Enter the book genre: ")
    is_reserved = False
    reserved_by = None
    issue_date = None
    due_date = None

    book = {
        "book_id" : book_id, 
        "book_title"  :book_title, 
        "book_author" : book_author, 
        "book_genre" : book_genre, 
        "is_reserved" : is_reserved, 
        "reserved_by" : reserved_by, 
        "issue_date" : issue_date,
        "due_date": due_date
        }
    
    books.append(book)
    print()
    print(f"Book '{book_title}' added successfully!") 

def reserve_book():
    if not books:
        print("No books available to reserve.")
        return

    student_id = input("Enter student ID: ")
    student_name = input("Enter student name: ")
    book_id = input("Enter the book ID to reserve: ")

    for book in books:
        if book["book_id"] == book_id:
            if book["is_reserved"]:
                print(f"Sorry, the book '{book['book_title']}' is already reserved.")
                return
            else:
                book["is_reserved"] = True
                book["reserved_by"] = student_name
                book["issue_date"] = datetime.now()
                book["due_date"] = datetime.now() + timedelta(days=7)
                reserved_books_id.append(book_id)
                lib_students.append(student_name)

                if not any(s["id"] == student_id for s in lib_students):
                    lib_students.append({"id": student_id, "name": student_name})

                print()
                print(f"Book '{book['book_title']}' reserved by {student_name}. Due in 7 days.")
                return
    print()
    print("Book ID not found!")

def return_book():
    if not books:
        print("No books in the system.")
        return

    student_id = input("Enter student ID: ")
    book_id = input("Enter the book ID to return: ")

    for book in books:
        if book["book_id"] == book_id and book["is_reserved"]:
            reserved_info = book["reserved_by"]

            # Check correct student
            if reserved_info["id"] != student_id:
                print("This book was not reserved by you or invalid student ID.")
                return

            return_date = datetime.now()
            due_date = book["due_date"]

            # Handle overdue books
            if return_date > due_date:
                print("Book is returned late — calculating fine.")
                calculate_fine()  # Will ask for student name or ID based on your version
            else:
                print("Book returned on time. No fine!")

            # Reset book info
            book["is_reserved"] = False
            book["reserved_by"] = None
            book["issue_date"] = None
            book["due_date"] = None

            if book_id in reserved_books_id:
                reserved_books_id.remove(book_id)

            print(f"Book '{book['book_title']}' successfully returned.")
            return

    print()
    print("Book not found or not reserved.")

def calculate_fine():
    if not books:
        print("No books in the system.")
        return

    student_id = input("Enter student ID: ")
    total_fine = 0
    student_found = False

    for book in books:
        if book["is_reserved"] and book["reserved_by"]["id"] == student_id:
            student_found = True
            return_date = datetime.now()
            due_date = book["due_date"]

            if return_date > due_date:
                days_late = (return_date - due_date).days
                fine_amount = days_late * 10  # ₹10 per day
                total_fine += fine_amount
                print(f"Book '{book['book_title']}' is {days_late} days late. Fine: ₹{fine_amount}")
            else:
                print(f"Book '{book['book_title']}' returned on time — no fine.")

    if not student_found:
        print("No records found for this student ID.")
        return

    if total_fine > 0:
        fines[student_id] = fines.get(student_id, 0) + total_fine
        print()
        print(f"Total fine for student ID {student_id}: ₹{total_fine}")
        print(f"Outstanding balance: ₹{fines[student_id]}")
    else:
        print()
        print("All books are within the due date — no fines!")


def generate_report_fines():
    if not fines:
        print("\nNo fines to report.")
        return

    print()
    print("------ Fine Report ------")

    for student_id, fine_amount in fines.items():
        # Try to find the student's name from the books list
        student_name = None
        for book in books:
            if (
                book["reserved_by"] 
                and isinstance(book["reserved_by"], dict)
                and book["reserved_by"].get("id") == student_id
            ):
                student_name = book["reserved_by"].get("name")
                break

        # Fallback if name not found
        student_display = f"{student_name} (ID: {student_id})" if student_name else f"Student ID: {student_id}"

        print(f"{student_display:<30} Fine: ₹{fine_amount}")

    print("--------------------------")


def search_book():
    if not books:
        print("\nNo books available in the library.")
        return

    keyword = input("Enter keyword (title/author/genre): ").lower()
    found_books = []

    for book in books:
        if (
            keyword in book["book_title"].lower()
            or keyword in book["book_author"].lower()
            or keyword in book["book_genre"].lower()
        ):
            found_books.append(book)

    if not found_books:
        print("\nNo books found matching your search.")
        return

    print()
    print("Search Results:")
    for book in found_books:
        if book["is_reserved"]:
            reserved_by = book["reserved_by"]["name"] if isinstance(book["reserved_by"], dict) else book["reserved_by"]
            status = f"Reserved by {reserved_by}"
        else:
            status = "Available"

        print(
            f"ID: {book['book_id']} | Title: {book['book_title']} | "
            f"Author: {book['book_author']} | Genre: {book['book_genre']} | Status: {status}"
        )


def display_menu():
    while True:
        print()
        print("*****---WELCOME---*****")
        print()
        print("1. Add Book")
        print("2. Reserve Book")
        print("3. Return Book")
        print("4. Calculate Fine")
        print("5. Generate Report Fines")
        print("6. Search Book")
        print("7. Exit")
        print()

        ch = int(input("Choose your opreation(1-7): "))

        if ch == 1:
            add_book()
        elif ch == 2:
            reserve_book()
        elif ch == 3:
            return_book()
        elif ch == 4:
            calculate_fine()
        elif ch == 5:
            generate_report_fines()
        elif ch == 6:
            search_book()
            pass
        elif ch == 7:
            print()
            print("---Have a nice day---")
            print()
            break
        else:
            print()
            print("Choose the correct operation")

def main():
    authenticate_user()

if __name__ == "__main__":
    main()