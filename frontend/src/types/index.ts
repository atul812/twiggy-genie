export type Profile = {
  name: string;
  email: string;
  city: string;
  address: string;
  lat: number | null;
  lng: number | null;
  diet: string;
  budget: number | null;
  allergens: string[];
  favourites: string[];
};
export type Dish = {
  cuisine: string;
  id: string;
  name: string;
  restaurant_id: string;
  restaurant_name: string;
  veg_type: string;
  jain_friendly: boolean;
  rating: number;
  spice_level: number;
  price: number;
  eta_minutes: number;
  quantity: number;
  is_open: boolean;
  allergens: string[];
};
export type Restaurant = {
  price: number;
  id: string;
  name: string;
  cuisine: string;
  is_open: boolean;
  rating: number;
  eta_minutes: number;
  matches: Dish[];
};
export type Cart = {
  max_eta_minutes?: number;
  items: Dish[];
  total: number;
  eta_minutes: number;
  city: string;
  address: string;
  diet: string;
  allergens: string[];
  budget: number | null;
  error: string | null;
  version: number;
};
export type Order = Cart & {
  order_id: string;
  status: string;
  created: number;
  history: {
    status: string;
    at: number;
  }[];
};
export type Message = {
  role: string;
  text: string;
  preview?: Cart;
  order?: Order;
  cards?: Dish[];
  mode?: string;
  trace?: {
    ok?: boolean;
    name: string;
    ms: number;
    result: string;
  }[];
};
