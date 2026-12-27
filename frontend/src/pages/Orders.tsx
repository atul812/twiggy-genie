import React from 'react';
import type { Order } from '../types';
import { CheckCircle2 } from 'lucide-react';
import { Button } from '../components/ui/button';
export function Tracking({
  order: o,
  act
}: {
  order: Order;
  act: (name: string, id: string) => void;
}) {
  return <article className="track">
    <div className="row">
      <b>
        {o.items[0].restaurant_name}
      </b>
      <strong>₹{o.total}</strong>
    </div>
    <p>{o.order_id} · {new Date(o.created * 1000).toLocaleString()}</p>
    <div className="my-4">
      {o.items.map(d => <div key={d.id}>{d.quantity} × {d.name}</div>)}
    </div>
    <div className="safe">
      <CheckCircle2 />
      {o.status.replaceAll('_', ' ')}
    </div>
    {o.status !== 'CANCELLED' && <div className="progress">
      {[1, 2, 3, 4, 5].map(i => <div key={i} className={o.history.length >= i ? 'done' : ''} />)}
    </div>}
    <p>{o.address}, {o.city}</p>
    <div className="chips mt-4">
      {['PLACED', 'ACCEPTED'].includes(o.status) && <button onClick={() => act('cancel_order', o.order_id)}>Cancel order</button>}
      <button onClick={() => act('reorder', o.order_id)}>Order again</button>
    </div>
  </article>;
}
