import React from 'react'
import {Search, Settings2, ShoppingBag, ReceiptText, ChevronDown, Check, Clock, AlertCircle, Sparkles} from 'lucide-react'
import type {Message} from '../types'
const steps:Record<string,[string,typeof Search]>={
  view_cart:['Checking your cart',ShoppingBag],set_constraints:['Applying your preferences',Settings2],
  search_dishes:['Finding matching dishes',Search],search_restaurants:['Comparing restaurants',Search],
  get_menu:['Checking the menu',ReceiptText],add_to_cart:['Adding to your cart',ShoppingBag],
  edit_cart:['Updating your cart',ShoppingBag],preview_order:['Reviewing your order',ReceiptText],
  place_order:['Submitting your approval',Check],list_orders:['Finding your orders',ReceiptText],
  track_order:['Checking delivery progress',Clock],cancel_order:['Cancelling the order',ReceiptText],
  reorder:['Checking your past order',ReceiptText]
}
export const stepTitle=(name:string)=>steps[name]?.[0]||name.replaceAll('_',' ')
export function Activity({trace}:{trace:Message['trace']}){
  if(!trace?.length)return null
  return <details className="activity"><summary><Sparkles/>{trace.length} tool {trace.length===1?'call':'calls'}<i/>{trace.reduce((n,t)=>n+t.ms,0)} ms<ChevronDown/></summary>
    {trace.map((t,i)=>{
      const Icon=t.ok===false?AlertCircle:steps[t.name]?.[1]||Check
      return <div key={i}><Icon/><div><b>{stepTitle(t.name)}</b><p>{t.name} · {t.result}</p></div><small>{t.ms} ms</small></div>
    })}
  </details>
}
