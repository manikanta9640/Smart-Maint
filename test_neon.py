
import psycopg2

try:
    conn = psycopg2.connect(
        "YOUR_NEON_CONNECTION_STRING"
    )

    print("Neon Database Connected Successfully!")

    cur = conn.cursor()

    cur.execute("""
    SELECT table_name
    FROM information_schema.tables
    WHERE table_schema = 'public'
    """)

    print("\nAvailable Tables:")

    for table in cur.fetchall():
        print(table[0])

    cur.close()
    conn.close()

except Exception as e:
    print("Connection Error:", e)
