import React from 'react'
import {Flame,Timer,Leaf,Shuffle,ArrowRight,IndianRupee,Sparkles} from 'lucide-react'
import {motion} from 'motion/react'
import type {Profile,Dish,Cart} from '../types'
import {baseName,groupDishes} from '../components/Food'
export function Welcome({p,cart,items,ask,discover,meal,hour}:{p:Profile,cart:Cart,items:Dish[],ask:(s:string)=>void,discover:()=>void,meal:string,hour:number}){
  const name=p.name.trim().split(' ')[0]
  const budget=Math.min(cart.budget||300,300)
  const minutes=Math.min(cart.max_eta_minutes||30,30)
  const prompts:[string,typeof Flame,string][]=[]
  const found=items.some(d=>d.veg_type==='veg'&&d.price<=budget&&d.spice_level>=4)
  if(found) prompts.push(['Spicy veg under ₹'+budget,Flame,'Show spicy veg food under ₹'+budget])
  if(items.some(d=>d.eta_minutes<=minutes)) prompts.push([meal+' in '+minutes+' min',Timer,'Find '+meal+' within '+minutes+' minutes'])
  if(!found&&items.some(d=>d.price<=budget))prompts.push(['Up to ₹'+budget,IndianRupee,'Show food up to ₹'+budget])
  if(items.some(d=>d.jain_friendly&&d.veg_type==='veg'))prompts.push(['Jain-friendly',Leaf,'Show Jain-friendly food'])
  if(items.some(d=>d.cuisine==='Healthy'))prompts.push(['Light & healthy',Leaf,'Find healthy options'])
  const groups=groupDishes(items)
  const surprise=()=>ask('Show me '+baseName(groups[Math.floor(Math.random()*groups.length)][0]))
  return <motion.div className="welcome" initial={{opacity:0,y:5}} animate={{opacity:1,y:0}}>
    <div className="hero">
      <div><p className="greeting">Good {hour<12?'morning':hour<17?'afternoon':'evening'}{name&&name!=='Guest'?', '+name[0].toUpperCase()+name.slice(1):''}!</p>
      <h1>What are you<br/><em>craving?<svg viewBox="0 0 200 14" aria-hidden="true"><path d="M3 11Q90-2 196 8" fill="none" stroke="currentColor" strokeWidth="4" strokeLinecap="round"/></svg></em></h1></div>
      <img className="mascot" src="/genie.svg" alt="Genie, your food assistant"/>
    </div>
    <p className="subtitle">Tell me your mood, budget or delivery time.</p>
    {!!items.length&&<div className="chips prompts">
      {prompts.slice(0,3).map(([label,Icon,s])=><button key={label} onClick={()=>ask(s)}><Icon/>{label}</button>)}
      {groups.length>1&&<button onClick={surprise}><Shuffle/>Surprise me</button>}
    </div>}
    <div className="row sectionTitle"><h2><Sparkles/>{groups.length===1?'A match for you':'Ideas for '+meal.toLowerCase()}</h2><button className="link" onClick={discover}>Discover <ArrowRight/></button></div>
  </motion.div>
}
