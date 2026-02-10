# Ingredient model logic
import datetime
import threading
import json

class Ingredient:
    """
        Class that represents a recipe's logic in the app.
    """

    # Constructor
    def __init__(self, name: str = "New Ingredient", calories: float = 0.0, quantity: int = 0):
        """
            TODO Document this class
        """
        self.id = IngredientIDGenerator.get_counter()
        self.name = name
        self.creation_date = datetime.datetime.now()
        self.have = False
        self.calories = calories
        self.quantity = quantity
        self.ammount = 0

        # TODO, maybe I should better create a new Class with the Ingredient Type, with the name (UNIQUE), calories and other info, and save that in DB

    # Method that returns the total recipe time
    def get_total_time(self) -> datetime.time:
        """
            Method that returns the total recipe time.
        """
        return self.cooking_time + self.rest_time
    
    # TODO Implement methods here

    # Returns the class values in a JSON format
    def to_json(self):
        """
            Returns the class values in a JSON format
        """
        return json.dumps(self, default=lambda o: o.__dict__,
                          sort_keys=False, indent=4)

# An auto ID generator for ingredients! TODO In the future, I should change this to get entities from DB, and use their IDs. Postgresql can generate this IDs
class IngredientIDGenerator:
    """
        An auto ID generator for ingredients! 
    """
    _counter = 0
    _counter_lock = threading.Lock()

    @classmethod
    def get_counter(cls) -> int:
        """
            Method that returns a new ID based on the internal counter.
        """
        with cls._counter_lock:
            cls._counter += 1
            if cls._counter == 65536:
                cls._counter = 0
            return cls._counter