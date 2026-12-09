class Outfit:
    def __init__(self, outfit_id, closet_id, name, items):
        self.outfit_id = outfit_id
        self.closet_id = closet_id
        self.name = name
        self.items = items   # items = list of ClothingItem

    def __str__(self):
        count = len(self.items)
        return f"Outfit: {self.name} (ID {self.outfit_id}) with {count} items"

    def __repr__(self):
        return f"Outfit(outfit_id={self.outfit_id}, closet_id={self.closet_id}, name={self.name!r}, items={self.items!r})"


    def item_count(self):
        """Return the number of items in this outfit."""
        return len(self.items)

    def is_empty(self):
        """Return True if this outfit has no items."""
        return len(self.items) == 0

    def has_item(self, item_id):
        """Return True if this outfit contains the given item_id."""
        return any(item.item_id == item_id for item in self.items)

    def describe(self):
        """Return a string description of this outfit and its items."""
        description = f"Outfit: {self.name} (ID {self.outfit_id})\n"
        if self.is_empty():
            description += "  No items in this outfit.\n"
        else:
            for item in self.items:
                description += f"  - {item}\n"
        return description
    
    def is_in_closet(self, closet_id):
        """Return True if this outfit belongs to the given closet_id."""
        return self.closet_id == closet_id


    
    