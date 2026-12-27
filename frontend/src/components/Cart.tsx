import React from 'react';
import { Clock3, ShieldCheck, ShoppingBag, X, Trash2, ArrowRight } from 'lucide-react';
import { Step, Photo } from './Food';
import { Button } from './ui/button';
import type { Cart, Dish } from '../types';
export function Basket({
  cart,
  review,
  change,
  close,
  clear,
  checkout,
  busy
}: {
  cart: Cart;
  review: string;
  change: (d: Dish, n: number) => void;
  close: () => void;
  clear: () => void;
  checkout: () => void;
  busy: boolean;
}) {
  return <>
    <div className="row">
      <h2><ShoppingBag />Your cart <small>
          {cart.items.reduce((s, d) => s + d.quantity, 0)}
        </small></h2>
      <button className="mobileCart" aria-label="Close cart" onClick={close}>
        <X />
      </button>
    </div>
    {!cart.items.length ? <div className="emptyCart">
      <svg viewBox="0 0 160 145" width="155" aria-hidden="true">
        <circle cx="80" cy="72" r="62" fill="#fff3e9" />
        <ellipse cx="79" cy="120" rx="50" ry="6" fill="#ffdfc4" />
        <g transform="rotate(-7 80 80)">
          <path d="M40 51h81l-7 61q-1 7-8 7H52q-7 0-7-7z" fill="#ffb976" />
          <path d="M40 51h67l-5 63q0 5-6 5H52q-7 0-7-7z" fill="#ff833e" />
          <path d="M55 63V43a18 18 0 0 1 36 0v20" fill="none" stroke="#99431f" strokeWidth="5" strokeLinecap="round" />
          <path d="M59 82v4m25-4v4m-19 4q6 7 13 0" fill="none" stroke="#652e18" strokeWidth="4" strokeLinecap="round" />
        </g>
        <path d="M120 12q1 12 12 13-11 2-12 13-2-11-12-13 11-1 12-13M22 60q1 8 9 9-8 1-9 9-1-8-9-9 8-1 9-9" fill="#ffa218" />
      </svg>
      <h3>Your cart is empty</h3>
      <p>Ask Genie for ideas or add a dish<br /> to get started.</p>
    </div> : <>
      <div className="row mt-6">
        <strong>
          {cart.items[0].restaurant_name}
        </strong>
        <button aria-label="Clear cart" onClick={clear}>
          <Trash2 />
        </button>
      </div>
      <div className="cartList">
        {cart.items.map(d => <div key={d.id} className="cartItem">
          <Photo name={d.name} />
          <div className="flex-1">
            <b>
              {d.name}
            </b>
            <div className="row mt-2"><Step n={d.quantity} change={n => change(d, n)} />₹{d.price * d.quantity}</div>
          </div>
        </div>)}
      </div>
      <div className="mt-auto">
        <p className={cart.error ? 'error' : 'safe'}>
          <ShieldCheck />
          {cart.error || 'Matches your preferences'}
        </p>
        <p className="meta my-4"><Clock3 />{cart.eta_minutes} min · {cart.address}, {cart.city}</p>
        <h2 className="row mb-4">Total <span>₹{cart.total}</span></h2>
        <Button disabled={!!cart.error || busy} className="w-full" onClick={checkout}>
          {review || 'Review order'}
          <ArrowRight />
        </Button>
      </div>
    </>}
  </>;
}
