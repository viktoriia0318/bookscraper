from itemadapter import ItemAdapter
import mysql.connector


class BookscraperPipeline:
    def process_item(self, item, spider):
        adapter = ItemAdapter(item)

        # remove whitespaces
        for field_name in adapter.field_names():
            value = adapter.get(field_name)
            if isinstance(value, str) and field_name != "description":
                adapter[field_name] = value.strip()

        # lowercase certain fields
        for key in ["category", "product_type"]:
            value = adapter.get(key)
            if isinstance(value, str):
                adapter[key] = value.lower()

        # convert prices to float
        for key in ["price", "price_excl_tax", "price_incl_tax", "tax"]:
            value = adapter.get(key)
            if isinstance(value, str):
                value = value.replace("£", "").strip()
                try:
                    adapter[key] = float(value)
                except ValueError:
                    adapter[key] = None

        # availability: "In stock (22 available)" -> 22
        availability = adapter.get("availability")
        if isinstance(availability, str):
            parts = availability.split("(")
            if len(parts) > 1:
                num = parts[1].split()[0]
                adapter["availability"] = int(num) if num.isdigit() else 0
            else:
                adapter["availability"] = 0

        # stars to number: "Three" -> 3
        stars = adapter.get("stars")
        if isinstance(stars, str):
            mapping = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
            adapter["stars"] = mapping.get(stars.strip().lower(), 0)

        return item


class SaveToMySQLPipeline:
    def __init__(self):
        self.conn = mysql.connector.connect(
            host="localhost",
            user="root",
            password="vg25680872"
        )

        self.cur = self.conn.cursor()

        # create database if missing
        self.cur.execute("CREATE DATABASE IF NOT EXISTS books")
        self.cur.execute("USE books")

        # create table
        self.cur.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INT NOT NULL AUTO_INCREMENT,
                url VARCHAR(500),
                title TEXT,
                product_type VARCHAR(255),
                price_excl_tax DECIMAL(10,2),
                price_incl_tax DECIMAL(10,2),
                tax DECIMAL(10,2),
                price DECIMAL(10,2),
                availability INT,
                stars INT,
                category VARCHAR(255),
                description TEXT,
                PRIMARY KEY(id)
            )
        """)

        self.conn.commit()
    def process_item(self, item, spider):
        self.cur.execute("""
            INSERT INTO books (
                url, title, product_type, price_excl_tax, price_incl_tax, tax, price,
                availability, stars, category, description
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            item.get("url"),
            item.get("title"),
            item.get("product_type"),
            item.get("price_excl_tax"),
            item.get("price_incl_tax"),
            item.get("tax"),
            item.get("price"),
            item.get("availability"),
            item.get("stars"),
            item.get("category"),
            item.get("description"),
        ))

        self.conn.commit()
        return item

    def close_spider(self, spider):
        self.cur.close()
        self.conn.close()