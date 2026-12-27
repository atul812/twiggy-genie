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
    min_spice: int=Field(1,ge=1,le=5)
    max_spice: int=Field(5,ge=1,le=5)
    open_only: bool=True
    limit: int=Field(10,ge=1,le=120)
    sort: Literal["rating","price","eta_minutes"]="rating"

class Menu(Search):
    restaurant_id: str=Field(pattern="^R[0-9]{3}$")
    limit: int=25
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
    order_id: str

class Result(BaseModel):
    ok: bool=True
    message: str
    restaurants: list[dict]|None=None
    dishes: list[dict]|None=None
    cart: dict|None=None
    confirmation_id: str|None=None
    requires_second_confirmation: bool|None=None
    order_id: str|None=None
    status: str|None=None
    order: dict|None=None
    orders: list[dict]|None=None

