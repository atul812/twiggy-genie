from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator
from .profile import Diet,normalize

class Empty(BaseModel):
    model_config=ConfigDict(extra="forbid")

class Limits(Empty):
    diet: Diet|None=None
    exclude_allergens: list[str]=[]
    max_eta_minutes: int|None=Field(None,ge=1)
    budget: int|None=Field(None,ge=1)
    min_spice: int|None=Field(None,ge=0,le=5)
    max_spice: int|None=Field(None,ge=0,le=5)
    _allergens=field_validator("exclude_allergens")(normalize)

class Search(Limits):
    city: str|None=None
    query: str=""
    cuisine: str=""
    restaurant_name: str=""
    dish_name: str=""
    veg_only: bool=False
    jain_friendly: bool=False
    max_price: int|None=Field(None,ge=1)
    min_rating: float=Field(0,ge=0,le=5)
    spice_level: int|None=Field(None,ge=1,le=5)
    min_spice: int|None=Field(None,ge=0,le=5)
    max_spice: int|None=Field(None,ge=0,le=5)
    open_only: bool=True
    limit: int=Field(10,ge=1,le=120)
    sort: Literal["rating","price","eta_minutes"]="rating"

class Menu(Search):
    restaurant_id: str=Field(pattern="^R[0-9]{3}$")
    limit: int=Field(25,ge=1,le=120)
    open_only: bool=False

class Add(Limits):
    dish_id: str=Field(pattern="^D[0-9]{4}$")
    quantity: int=Field(1,ge=1,le=99)
    replace_cart: bool=False

class Edit(Empty):
    operation: Literal["set","remove","clear","replace"]
    dish_id: str|None=None
    quantity: int=Field(1,ge=0,le=99)
    replacement_id: str|None=None
    replace_cart: bool=False

class Place(Empty):
    confirmation_id: str=Field(min_length=1)

class OrderRef(Empty):
    order_id: str=Field(min_length=1)

class Dish(BaseModel):
    id: str
    restaurant_id: str
    name: str
    restaurant_name: str
    city: str
    cuisine: str
    veg_type: Literal["veg", "egg", "nonveg"]
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    eta_minutes: int
    rating: float
    is_open: bool


class Restaurant(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class Match(Restaurant):
    matches: list[Dish]
    price: int
    eta_minutes: int


class Item(Dish):
    quantity: int


class Cart(BaseModel):
    items: list[Item]
    total: int
    eta_minutes: int
    version: int
    city: str
    address: str
    lat: float
    lng: float
    diet: Diet
    allergens: list[str]
    budget: int | None
    max_eta_minutes: int | None
    error: str | None


class Event(BaseModel):
    status: str
    at: int


class Order(Cart):
    order_id: str
    created: int
    status: str
    history: list[Event]


class Result(BaseModel):
    ok: bool
    message: str


class Restaurants(Result):
    restaurants: list[Match]


class Dishes(Result):
    dishes: list[Dish]


class MenuResult(Dishes):
    restaurants: list[Restaurant]


class Basket(Result):
    cart: Cart


class Preview(Basket):
    confirmation_id: str
    requires_second_confirmation: bool


class Receipt(Result):
    order_id: str
    status: str
    order: Order


class Placement(Result):
    # A placement produces either a receipt or a second approval challenge.
    model_config = ConfigDict(json_schema_extra={"oneOf": [
        {"required": ["order_id", "status", "order"],
         "properties": {"order_id": {"type": "string"}, "status": {"type": "string"},
                        "order": {"type": "object"}}, "not": {"required": ["confirmation_id"]}},
        {"required": ["cart", "confirmation_id", "requires_second_confirmation"],
         "properties": {"cart": {"type": "object"}, "confirmation_id": {"type": "string"},
                        "requires_second_confirmation": {"const": True}}, "not": {"required": ["order_id"]}},
    ]})
    order_id: str | None = None
    status: str | None = None
    order: Order | None = None
    cart: Cart | None = None
    confirmation_id: str | None = None
    requires_second_confirmation: bool | None = None


class History(Result):
    orders: list[Order]
