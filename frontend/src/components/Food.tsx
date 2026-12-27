import React from 'react';
import { Clock3, Heart, Star, Plus, Minus, Flame } from 'lucide-react';
import type { Dish } from '../types';
const grid = ['paneer', 'biryani', 'dosa', 'noodles', 'salad|sprouts', 'idli', 'pav bhaji', 'jamun', 'fried rice', 'makhani', 'paratha', 'brownie', 'bhel', 'chicken', 'custard', 'rice'];
const more = ['chilli paneer', 'chole', 'crab', 'dabeli', 'fish', 'grilled', 'jeera', 'kung', 'medu', 'khichdi', 'pani', 'chikki', 'prawn', 'rasmalai', 'upma', 'rogan', 'vada pav', 'manchurian', 'thali', 'kathi', 'tikka', 'chettinad', 'egg fried', 'egg biryani', 'butter chicken'];
export function Photo({
  name
}: {
  name: string;
}) {
  const s = name.toLowerCase();
  const index = more.findIndex(n => s.includes(n)),
    size = index < 0 ? 4 : 5;
  const i = index < 0 && s.includes('biryani') ? 1 : index < 0 ? Math.max(0, grid.findIndex(n => new RegExp(n).test(s))) : index;
  return <div role="img" aria-label={name + " illustration"} className="photo" style={{
    backgroundImage: 'url(/' + (size === 4 ? 'food' : 'more') + '.jpg)',
    backgroundSize: size * 100 + '% ' + size * 100 + '%',
    backgroundPosition: i % size * 100 / (size - 1) + '% ' + Math.floor(i / size) * 100 / (size - 1) + '%'
  }} />;
}
export function Step({
  n,
  change
}: {
  n: number;
  change: (n: number) => void;
}) {
  return <div className="step">
    <button aria-label="Decrease quantity" onClick={() => change(n - 1)}>
      <Minus />
    </button>
    {n}
    <button aria-label="Increase quantity" onClick={() => change(n + 1)}>
      <Plus />
    </button>
  </div>;
}
export function Card({
  dish: d,
  n,
  fav,
  like,
  change
}: {
  dish: Dish;
  n: number;
  fav: boolean;
  like: () => void;
  change: (n: number) => void;
}) {
  return <article className="dish">
    <Photo name={d.name} />
    <button className="like" aria-label="Favourite" aria-pressed={fav} onClick={like}>
      <Heart fill={fav ? '#FF5A1F' : 'white'} color={fav ? '#FF5A1F' : '#50443c'} />
    </button>
    <section>
      <div className="meta"><span className={'veg ' + d.veg_type} title={d.veg_type} /> {d.veg_type === 'veg' && d.jain_friendly ? 'Jain' : d.veg_type} <Flame size={13} />{d.spice_level}/5 <span className="flex-1" /><Star fill="#ffb32c" color="#ffb32c" size={14} />{d.rating}</div>
      <h3>
        {d.name}
      </h3>
      <p>
        {d.restaurant_name}
      </p>
      <div className="meta mt-2"><Clock3 size={14} />{d.eta_minutes} min</div>
      <div className="row mt-3">
        <strong>₹{d.price}</strong>
        {!d.is_open ? 'Closed' : n ? <Step n={n} change={change} /> : <button className="add" onClick={() => change(1)}>Add <Plus size={15} /></button>}
      </div>
    </section>
  </article>;
}
