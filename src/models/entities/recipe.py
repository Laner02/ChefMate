# Recipe model logic
import datetime
import threading
import json

class Recipe:
    """
        Class that represents a recipe's logic in the app.
    """

    # Constructor
    def __init__(self, title: str = "New Recipe", short_description: str = "Short description",
                 cooking_time: datetime.time = datetime.time(), rest_time: datetime.time = datetime.time(),
                 difficulty: float = 0.5):
        """
            TODO Document this class
        """
        self.id = RecipeIDGenerator.get_counter()
        self.title = title
        self.short_description = short_description
        self.creation_date = datetime.datetime.now()
        self.cooking_time = cooking_time
        self.rest_time = rest_time
        self.difficulty = difficulty  # TODO Clamp this so we round the values to .0 or .5
        self.rating = 0     # 0 rating at first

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

# An auto ID generator for recipes! TODO In the future, I should change this to get entities from DB, and use their IDs. Postgresql can generate this IDs
class RecipeIDGenerator:
    """
        An auto ID generator for recipes! 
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