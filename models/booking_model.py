from models.database import get_connection
import pandas as pd

def save_booking(customer, booking):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO customers(name,email,phone) VALUES (?,?,?)",
        (customer["name"], customer["email"], customer["phone"])
    )
    customer_id = cur.lastrowid

    cur.execute(
        """INSERT INTO bookings(customer_id, booking_type, date, time)
           VALUES (?,?,?,?)""",
        (customer_id, booking["type"], booking["date"], booking["time"])
    )

    booking_id = cur.lastrowid
    conn.commit()
    conn.close()
    return booking_id

def fetch_all_bookings():
    conn = get_connection()
    df = pd.read_sql("SELECT * FROM bookings", conn)
    conn.close()
    return df
