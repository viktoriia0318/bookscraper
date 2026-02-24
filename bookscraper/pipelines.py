from itemadapter import ItemAdapter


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