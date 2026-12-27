import React from 'react'
import {ArrowRight, Check, Clock3, MapPin, ShieldCheck, ShoppingBag, Store, TriangleAlert, X, Trash2, Pencil} from 'lucide-react'
import {Step,Photo} from './Food'
import {Button} from './ui/button'
import type {Cart,Dish} from '../types'

export function Basket({cart:c,review,change,close,clear,checkout,busy,edit,discover,preferences}:{
  cart:Cart,review:string,change:(d:Dish,n:number)=>void,close:()=>void,clear:()=>void,checkout:()=>void,
  busy:boolean,edit:()=>void,discover:()=>void,preferences:()=>void
}){
  const count=c.items.reduce((sum,d)=>sum+d.quantity,0)
  const over=c.budget && c.total>c.budget
  const second=review==='Confirm again'
  return <>
    <div className="row cartTitle">
      <h2><ShoppingBag/>{review?'Review order':'Your cart'}<small>{count}</small></h2>
      {count>0&&!review&&<button className="clear" onClick={clear}>Clear</button>}
      {review&&<button className="link" onClick={edit}><Pencil/>Edit</button>}
      <button className="mobileCart" aria-label="Close cart" onClick={close}><X/></button>
    </div>
    {!count?<div className="emptyCart">
      <img width="176" src="/bag.svg" alt=""/>
      <h3>Your cart is empty</h3>
      <p>Pick a dish or ask Genie to find something you’ll love.</p>
      <button className="link" onClick={discover}>Explore restaurants <ArrowRight/></button>
    </div>:<>
      <div className="cartBody">
        <div className="store"><Store/><b>{c.items[0].restaurant_name}</b></div>
        {c.items.map(d=><div className="cartItem" key={d.id}>
          <Photo name={d.name}/>
          <div>
            <div className="row"><b>{d.name}</b>{!review&&<button aria-label={'Remove '+d.name} onClick={()=>change(d,0)}><Trash2/></button>}</div>
            <div className="row">{review?<p>{d.quantity} × ₹{d.price}</p>:<Step n={d.quantity} change={n=>change(d,n)}/>}<strong>₹{d.price*d.quantity}</strong></div>
          </div>
        </div>)}
        {c.error?<section className="problem">
          <TriangleAlert/><div><b>{over?'₹'+(c.total-c.budget!)+' over your limit': 'Check your cart'}</b>
          <p>{over?'Your limit is ₹'+c.budget+'. Remove an item or check your spending limit.':c.error}</p>
          <button onClick={preferences}>View preferences</button></div>
        </section>:<div className="safe"><ShieldCheck/><div><b>Preferences checked</b><p>{c.diet==='nonveg'?'All diets':c.diet} · {c.allergens.length?'Excludes '+c.allergens.join(', ').replaceAll('_',' '):'No exclusions set'}</p></div></div>}
        <div className="delivery">
          <div><Clock3/><span>Delivery estimate</span><b>{c.eta_minutes} min</b></div>
          <div><MapPin/><span>{c.address}, {c.city}</span></div>
        </div>
      </div>
      <div className="bill">
        {review&&<div className="approval"><b>{second?'One more confirmation':'Ready to place your order?'}</b><p>{second?'Your total exceeds ₹2,000. Confirm again to place this order.':'Check your items and address. No real payment is taken.'}</p></div>}
        <div className="row"><p>Items ({count})</p>₹{c.total}</div>
        <div className="row"><p>Delivery & fees</p>₹0</div>
        <h2 className="row">Total <span>₹{c.total}</span></h2>
        <Button className="w-full" disabled={!!c.error||busy} onClick={checkout}>{review||'Review order'}{review?<Check/>:<ArrowRight/>}</Button>
      </div>
    </>}
  </>
}
