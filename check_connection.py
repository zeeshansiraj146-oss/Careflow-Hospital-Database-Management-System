import mysql.connector

pw = input("MySQL root password (leave empty if none): ")
for host in ("localhost", "127.0.0.1"):
    for pure in (True, False):
        try:
            con = mysql.connector.connect(user="root", password=pw, host=host, port=3306, use_pure=pure)
            cur = con.cursor()
            cur.execute("SELECT CURRENT_USER(), VERSION()")
            who, ver = cur.fetchone()
            cur.execute("SHOW DATABASES")
            dbs = [d[0] for d in cur.fetchall()]
            print(f"OK    host={host:<10} use_pure={pure!s:<5} user={who} version={ver} hospital_db={'hospital_db' in dbs}")
            con.close()
        except mysql.connector.Error as e:
            print(f"FAIL  host={host:<10} use_pure={pure!s:<5} {e.errno}: {e.msg}")
        except ImportError:
            print(f"SKIP  host={host:<10} use_pure={pure!s:<5} (C extension not installed, that is fine)")
