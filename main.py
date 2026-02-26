import sqlite3
from datetime import datetime
from typing import List, Optional


# =========================
# Database Layer
# =========================

class Database:
    def __init__(self, db_file="tracker.db"):
        self.conn = sqlite3.connect(db_file)
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):

        self.conn.executescript("""

        CREATE TABLE IF NOT EXISTS units(
            id INTEGER PRIMARY KEY,
            symbol TEXT UNIQUE,
            name TEXT,
            type TEXT,
            note TEXT
        );

        CREATE TABLE IF NOT EXISTS categories(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS tasks(
            id INTEGER PRIMARY KEY,
            name TEXT,
            category_id INTEGER,
            measurable INTEGER,
            unit_id INTEGER,
            recurrence TEXT,
            start_date TEXT,
            FOREIGN KEY(category_id) REFERENCES categories(id),
            FOREIGN KEY(unit_id) REFERENCES units(id)
        );

        CREATE TABLE IF NOT EXISTS tags(
            id INTEGER PRIMARY KEY,
            name TEXT UNIQUE
        );

        CREATE TABLE IF NOT EXISTS task_tags(
            task_id INTEGER,
            tag_id INTEGER,
            PRIMARY KEY(task_id, tag_id)
        );

        CREATE TABLE IF NOT EXISTS logs(
            id INTEGER PRIMARY KEY,
            task_id INTEGER,
            date TEXT,
            qty REAL,
            done INTEGER,
            FOREIGN KEY(task_id) REFERENCES tasks(id)
        );

        """)

        self.conn.commit()


# =========================
# Unit Model
# =========================

class Unit:

    def __init__(self, db: Database):
        self.db = db

    def get_or_create(self, symbol: str):

        cur = self.db.conn.cursor()

        cur.execute(
            "SELECT id FROM units WHERE symbol=?",
            (symbol,)
        )

        row = cur.fetchone()

        if row:
            return row[0]

        print("Unknown unit:", symbol)

        name = input("Name of quantity: ")
        type_ = input("Type (currency/time/etc): ")
        note = input("Description: ")

        cur.execute("""
        INSERT INTO units(symbol,name,type,note)
        VALUES(?,?,?,?)
        """,(symbol,name,type_,note))

        self.db.conn.commit()

        return cur.lastrowid


# =========================
# Category Model
# =========================

class Category:

    def __init__(self, db):
        self.db = db

    def get_or_create(self,name):

        cur = self.db.conn.cursor()

        cur.execute(
            "SELECT id FROM categories WHERE name=?",
            (name,)
        )

        row = cur.fetchone()

        if row:
            return row[0]

        cur.execute(
            "INSERT INTO categories(name) VALUES(?)",
            (name,)
        )

        self.db.conn.commit()

        return cur.lastrowid


# =========================
# Tag Model
# =========================

class Tag:

    def __init__(self,db):
        self.db=db

    def get_or_create(self,name):

        cur=self.db.conn.cursor()

        cur.execute(
            "SELECT id FROM tags WHERE name=?",
            (name,)
        )

        row=cur.fetchone()

        if row:
            return row[0]

        cur.execute(
            "INSERT INTO tags(name) VALUES(?)",
            (name,)
        )

        self.db.conn.commit()

        return cur.lastrowid


# =========================
# Recurrence
# =========================

class Recurrence:

    def ask():

        print("Recurrence examples:")

        print("daily")
        print("5/week")
        print("1/month")
        print("2/6days")

        return input("Recurrence rule: ")


# =========================
# Task Model
# =========================

class Task:

    def __init__(self,db):

        self.db=db
        self.unit_model=Unit(db)
        self.category_model=Category(db)
        self.tag_model=Tag(db)


    def create(self):

        name=input("Task name: ")

        category=input("Category: ")
        category_id=self.category_model.get_or_create(category)

        measurable=input("Measurable? y/n: ")=="y"

        unit_id=None

        if measurable:

            symbol=input("Unit symbol: ")

            unit_id=self.unit_model.get_or_create(symbol)


        recurrence=Recurrence.ask()

        start_date=input("Start date YYYY-MM-DD: ")

        cur=self.db.conn.cursor()

        cur.execute("""

        INSERT INTO tasks(
        name,
        category_id,
        measurable,
        unit_id,
        recurrence,
        start_date

        )

        VALUES(?,?,?,?,?,?)

        """,(name,
             category_id,
             measurable,
             unit_id,
             recurrence,
             start_date))

        task_id=cur.lastrowid


        tags=input("Tags comma separated: ")

        for t in tags.split(","):

            t=t.strip()

            if t:

                tag_id=self.tag_model.get_or_create(t)

                cur.execute("""

                INSERT OR IGNORE INTO task_tags
                VALUES(?,?)

                """,(task_id,tag_id))


        self.db.conn.commit()

        print("Task created")


# =========================
# Logging Model
# =========================

class Logger:

    def __init__(self,db):

        self.db=db


    def log(self):

        cur=self.db.conn.cursor()

        cur.execute("SELECT id,name,measurable FROM tasks")

        rows=cur.fetchall()

        for r in rows:

            print(r[0],r[1])


        task_id=int(input("Task id: "))

        date=str(datetime.now().date())

        cur.execute(
            "SELECT measurable FROM tasks WHERE id=?",
            (task_id,)
        )

        measurable=cur.fetchone()[0]

        qty=0

        if measurable:

            qty=float(input("Quantity: "))

        else:

            done=input("Done? y/n: ")=="y"

            qty=1 if done else 0


        done=1 if qty>0 else 0


        cur.execute("""

        INSERT INTO logs(
        task_id,
        date,
        qty,
        done
        )

        VALUES(?,?,?,?)

        """,(task_id,date,qty,done))

        self.db.conn.commit()

        print("Logged")


# =========================
# CLI
# =========================

class CLI:

    def __init__(self):

        self.db=Database()

        self.task=Task(self.db)

        self.logger=Logger(self.db)


    def run(self):

        while True:

            print()

            print("1 Create task")
            print("2 Log task")
            print("3 Exit")

            c=input("> ")

            if c=="1":

                self.task.create()

            elif c=="2":

                self.logger.log()

            elif c=="3":

                break



if __name__=="__main__":

    CLI().run()
