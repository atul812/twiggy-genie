import React from 'react'
import { Check, MapPin, RotateCcw, CircleCheck, CircleX } from 'lucide-react'
import type {Order} from '../types'
import {Photo} from '../components/Food'

const steps=['PLACED','ACCEPTED','PREPARING','OUT_FOR_DELIVERY','DELIVERED']
export function Tracking({order:o,act}:{order:Order,act:(name:string,id:string)=>void}){
  const cancelled=o.status==='CANCELLED'
  const done=o.status==='DELIVERED'
  const pos=steps.indexOf(o.status)
  return <article className={'track '+(cancelled?'cancelled':'')}>
    <div className="row"><strong className="status">{cancelled?<CircleX/>:<CircleCheck/>}{o.status==='PLACED'?'Order placed':o.status.toLowerCase().replaceAll('_',' ')}</strong><b>₹{o.total}</b></div>
    <div className="orderHead"><Photo name={o.items[0].name}/><div><h3>{o.items[0].restaurant_name}</h3>
      <p>{new Date(o.created*1000).toLocaleString('en-IN',{day:'numeric',month:'short',hour:'numeric',minute:'2-digit'})} · {o.order_id}</p></div></div>
    <p>{o.items.map(d=>d.quantity+' × '+d.name).join(', ')}</p>
    {!cancelled&&<ol className="timeline" aria-label="Delivery progress">{steps.map((s,i)=><li key={s} className={i<=pos?'reached':''} aria-current={i===pos?'step':undefined}>
      <span>{i<=pos&&<Check/>}</span>{s.toLowerCase().replaceAll('_',' ')}
    </li>)}</ol>}
    <p className="meta"><MapPin/>{o.address}, {o.city}</p>
    <div className="row orderActions">
      {!cancelled&&pos<2&&<button onClick={()=>act('cancel_order',o.order_id)}>Cancel order</button>}
      {!done&&!cancelled&&<span className="live">Live updates</span>}
      {(done||cancelled)&&<button className="link" onClick={()=>act('reorder',o.order_id)}><RotateCcw/>Order again</button>}
    </div>
  </article>
}
