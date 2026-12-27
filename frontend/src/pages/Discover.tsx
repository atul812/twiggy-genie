import React,{useState} from 'react'
import {ArrowLeft,Clock3,Search,Star,ArrowUpDown,X,ChevronRight} from 'lucide-react'
import {Photo} from '../components/Food'
import type {Restaurant} from '../types'

export function Discover({city,rows,query,search,menu,rid,loading,failed}:{
  city:string,rows:Restaurant[],query:string,search:(value:string)=>void,menu:(id:string)=>void,
  rid:string,loading:boolean,failed:boolean
}){
  const [cuisine,filter]=useState('')
  const [sort,order]=useState<'rating'|'price'|'eta_minutes'>('rating')
  const cuisines=[...new Set(rows.map(r=>r.cuisine))].sort()
  const result=rows.filter(r=>!cuisine||r.cuisine===cuisine).sort((a,b)=>sort==='rating'?b.rating-a.rating:a[sort]-b[sort])
  if(rid){
    const r=rows[0]
    return <>
      <button className="link back" onClick={()=>menu('')}><ArrowLeft/> {query?'Back to results':'All restaurants'}</button>
      {r&&<div className="menuHead"><p>{r.cuisine} · {city}</p><h1>{r.name}</h1>
      <div className="meta"><Star/>{r.rating.toFixed(1)} · {r.is_open?'Open now':'Closed'}</div></div>}
      {query&&<div className="row sectionTitle">
        <span>Results for “{query}”</span>
        <button className="link" onClick={()=>{search('');filter('')}}>Show full menu</button>
      </div>}
    </>
  }
  return <>
    <div className="pageTitle"><h1>Discover <em>{city}</em></h1><p>Open restaurants that match your preferences.</p></div>
    <label className="search"><Search/><input value={query} onChange={e=>{search(e.target.value);filter('')}} placeholder="Search dishes, restaurants or cuisines"/>
      {query&&<button aria-label="Clear search" onClick={()=>{search('');filter('')}}><X/></button>}</label>
    {!failed&&!loading&&<>
      {!!rows.length&&<div className="chips filters">
        {['',...cuisines].map(name=><button key={name} aria-pressed={cuisine===name} onClick={()=>filter(name)}>{name||'All cuisines'}</button>)}
      </div>}
      <div className="row sectionTitle"><h2>{result.length} {result.length===1?'restaurant':'restaurants'}</h2>
        <label className="sort"><ArrowUpDown/><select value={sort} onChange={e=>order(e.target.value as typeof sort)} aria-label="Sort restaurants">
          <option value="rating">Top rated</option><option value="eta_minutes">Fastest first</option><option value="price">Lowest price</option>
        </select></label>
      </div>
      <div className="restaurants">{result.map(r=><button key={r.id} className="restaurant" onClick={()=>menu(r.id)}>
        <div className="cover"><Photo name={r.matches[0].name}/><span className="rating"><Star/>{r.rating.toFixed(1)}</span></div>
        <section><div className="row"><h3>{r.name}</h3><ChevronRight/></div><p>{r.cuisine}</p>
        <div className="meta"><Clock3/>From {r.eta_minutes} min <i/> From ₹{r.price}</div></section>
      </button>)}</div>
      {!result.length&&!!cuisine&&<button className="link" onClick={()=>filter('')}>Show all cuisines</button>}
    </>}
  </>
}
