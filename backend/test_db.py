from app.database import test_connection

try:
    database = test_connection()

    print("MySQL Connected Successfully!")
    print("Database Name:", database)

except Exception as error:
    print("Database Connection Failed!")
    print(error)