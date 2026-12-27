from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator

CITIES = {"Bengaluru":(12.9716,77.5946),"Delhi":(28.6139,77.209),"Mumbai":(19.076,72.8777),
          "Chennai":(13.0827,80.2707),"Hyderabad":(17.385,78.4867),"Pune":(18.5204,73.8567)}
Diet = Literal["veg","jain","nonveg","eggetarian"]
ALLERGENS = ("peanut","tree_nut","soy","egg","shellfish","gluten","dairy")
ALIASES = {"milk":"dairy","lactose":"dairy","groundnut":"peanut","groundnuts":"peanut","soya":"soy",
           "wheat":"gluten","prawn":"shellfish","prawns":"shellfish","crab":"shellfish","almond":"tree_nut","cashew":"tree_nut"}

def normalize(values: list[str]) -> list[str]:
    out=set()
    for raw in values:
        key=raw.strip().lower().replace("-","_").replace(" ","_")
        if key in ("nut","nuts"):
            out.update(["peanut","tree_nut"])
            continue
        key=ALIASES.get(key,ALIASES.get(key.removesuffix("s"),key.removesuffix("s")))
        if key not in ALLERGENS:
            raise ValueError(f"Unsupported allergen: {key}")
        out.add(key)
    return sorted(out)

class Profile(BaseModel):
    name: str = Field(default="Guest",min_length=1,max_length=60)
    city: str = "Bengaluru"
    diet: Diet = "nonveg"
    allergens: list[str] = []
    budget: int | None = Field(None,gt=0,le=1000000)
    address: str = Field("City centre",min_length=1,max_length=250)
    lat: float | None = Field(None,ge=-90,le=90)
    lng: float | None = Field(None,ge=-180,le=180)
    favourites: list[str] = Field(default=[],max_length=3000)

    _allergens = field_validator("allergens")(normalize)

    @model_validator(mode="after")
    def location(self):
        self.city=self.city.strip().title()
        if self.city not in CITIES or (self.lat is None)!=(self.lng is None):
            raise ValueError("Select a supported city and provide both coordinates or neither")
        if self.lat is None:
            self.lat,self.lng=CITIES[self.city]
        return self

