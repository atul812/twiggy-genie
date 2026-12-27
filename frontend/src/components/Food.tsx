import React, { useState } from 'react';
import { Clock3, Heart, Star, Plus, Minus, Flame, X, ChevronDown, Check } from 'lucide-react';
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
    backgroundImage: 'url(/' + (size === 4 ? 'food' : 'more') + '.jpg), url(/mark.svg)',
    backgroundSize: size * 100 + '% ' + size * 100 + '%, 30%',
    backgroundPosition: i % size * 100 / (size - 1) + '% ' + Math.floor(i / size) * 100 / (size - 1) + '%, center'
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
export const baseName = (dish: Dish) => dish.name.split(' (')[0]
export function groupDishes(items: Dish[]) {
  const groups = new Map<string, Dish[]>()
  for (const item of items) {
    const key = baseName(item)
    const group = groups.get(key) || []
    if (!group.some(d=>d.id===item.id)) group.push(item)
    groups.set(key, group)
  }
  return [...groups.values()]
}
export function Card({options,cart,favourites,like,change}:{
  options:Dish[],cart:Dish[],favourites:string[],like:(d:Dish)=>void,change:(d:Dish,n:number)=>void
}){
  const dialog=React.useRef<HTMLDialogElement>(null)
  const [choice,select]=useState('')
  const d=options.find(item=>item.id===choice) || options.find(item=>cart.some(c=>c.id===item.id)) || options[0]
  const n=cart.find(item=>item.id===d.id)?.quantity||0
  const fav=favourites.includes(d.id)
  return <article className="dish">
    <div className="dishImage">
      <Photo name={d.name}/>
      <button className="like" aria-label={(fav?'Unsave ':'Save ')+d.name} aria-pressed={fav} onClick={()=>like(d)}>
        <Heart fill={fav?'currentColor':'none'}/>
      </button>
      <span className="rating"><Star/>{d.rating.toFixed(1)}</span>
    </div>
    <section>
      <div className="facts"><span className={'veg '+d.veg_type}/>{d.jain_friendly&&d.veg_type==='veg'?'Jain':d.veg_type==='nonveg'?'Non-veg':d.veg_type==='veg'?'Veg':'Egg'}<i/><Clock3/>{d.eta_minutes} min<i/><Flame/>{d.spice_level}/5</div>
      <h3>{d.name}</h3><p>{d.restaurant_name}</p>
      {options.length>1&&<>
        <button className="compare" onClick={()=>dialog.current?.showModal()}>Compare {options.length} options <ChevronDown/></button>
        <dialog className="options" ref={dialog} aria-label={'Compare '+baseName(d)}>
          <div className="row"><h2>Choose your {baseName(d)}</h2><button aria-label="Close options" onClick={()=>dialog.current?.close()}><X/></button></div>
          {options.map(item=><button className="option" key={item.id} aria-pressed={item.id===d.id} onClick={()=>{select(item.id);dialog.current?.close()}}>
            <div><b>{item.name}</b><p>{item.restaurant_name}</p>
              <span className="facts"><Clock3/>{item.eta_minutes} min<i/><Star/>{item.rating.toFixed(1)}<i/><Flame/>{item.spice_level}/5</span>
              {item.allergens.length>0&&<p>Contains {item.allergens.join(', ').replaceAll('_',' ')}</p>}
            </div>
            <strong>₹{item.price}</strong><span>{item.id===d.id&&<Check/>}</span>
          </button>)}
        </dialog>
      </>}
      {d.allergens.length>0&&<details className="ingredients"><summary>Allergens</summary>{d.allergens.join(', ').replaceAll('_',' ')}</details>}
      <div className="row cost"><strong>₹{d.price}</strong>
        {!d.is_open?'Closed':n?<Step n={n} change={qty=>change(d,qty)}/>:<button className="add" onClick={()=>change(d,1)}>Add <Plus/></button>}
      </div>
    </section>
  </article>
}
