import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import {Activity,stepTitle} from './components/Activity'
import {Welcome} from './pages/Welcome'
import {Discover} from './pages/Discover'
import {groupDishes} from './components/Food'
import { ArrowUp, Plus, Compass, ReceiptText, Heart, SlidersHorizontal, Menu, X, ShoppingBag, MapPin, ChevronDown, Search, Timer, Leaf, Mic, Volume2, ArrowRight, MessageCircle, ChevronRight, Sparkles, RotateCcw } from 'lucide-react';
import { api, send } from './services/api';
import { speak, listen } from './hooks/voice';
import { Card, Photo } from './components/Food';
import { Button } from './components/ui/button';
import { Basket } from './components/Cart';
import { Account } from './pages/Account';
import { Tracking } from './pages/Orders';
import type { Profile, Dish, Order, Message, Cart, Restaurant } from './types';
import './style.css';
const qc = new QueryClient({
  defaultOptions: {
    queries: {
      retry: false,
      refetchOnWindowFocus: false
    }
  }
});
const navigation = [['Discover', Compass], ['My orders', ReceiptText], ['Favourites', Heart]] as const;
const hour = Number(new Intl.DateTimeFormat('en-IN', {hour: 'numeric', hour12: false, timeZone: 'Asia/Kolkata'}).format(new Date())),
  meal = hour < 11 ? 'Breakfast' : hour < 16 ? 'Lunch' : hour < 19 ? 'Snacks' : 'Dinner';
const empty: Cart = {
  items: [],
  total: 0,
  eta_minutes: 0,
  city: '',
  address: '',
  diet: '',
  allergens: [],
  budget: null,
  error: null,
  version: 0
};
function App() {
  const [p, setP] = useState<Profile>(),
    [page, setPage] = useState(location.hash === '#onboard' ? 'Preferences' : 'Genie'),
    [loading, load] = useState(true);
  const [cart, basket] = useState(empty),
    [orders, setOrders] = useState<Order[]>([]),
    [review, setReview] = useState(''),
    [secret, key] = useState('');
  const [toast, alert] = useState(''),
    [drawer, open] = useState(''),
    [busy, wait] = useState(false),
    [text, type] = useState(''),
    [progress, status] = useState(''),
    [listening, setListening] = useState(false);
  const [chats, recent] = useState<{
      id: string;
      title: string;
    }[]>([]),
    [messages, chat] = useState<Message[]>([]),
    [cid, session] = useState<string>();
  const [q, search] = useState(''),
    [rid, menu] = useState(''),
    [revision, refresh] = useState(0);
  const scroll = useRef<HTMLDivElement>(null),
    field = useRef<HTMLTextAreaElement>(null);
  const stopVoice = useRef<(() => void) | undefined>(undefined);
  const knownOrderStatuses = useRef<Record<string, string>>({});
  const currentPage = useRef(page);
  currentPage.current = page;
  const [ready,readyCart]=useState(false)
  const [failure,fail]=useState('')
  const [stages,log]=useState<Message['trace']>([])
  const [confirmAction,confirmWith]=useState<{title:string,detail:string,label:string,run:()=>void}>()
  const dialog=useRef<HTMLDialogElement>(null)
  useEffect(()=>{if(confirmAction)dialog.current?.showModal();else dialog.current?.close()},[confirmAction])
  useEffect(()=>{if(field.current){field.current.style.height='auto';field.current.style.height=field.current.scrollHeight+'px'}},[text,page])
  const notify = (s: string) => {
    alert(s);
    setTimeout(() => alert(old => old === s ? '' : old), 3800);
  };
  const error = (e: Error) => notify(e.message);
  function go(s: string) {
    setPage(s);
    fail('');
    open('');
    search('');
    menu('');
    scroll.current?.scrollTo(0, 0);
  }
  function fresh() {
    go('Genie');
    session(undefined);
    chat([]);
    type('');
    field.current?.focus();
  }
  async function sync() {
    const [a, b, c] = await Promise.all([api('view_cart', {}), api('list_orders', {}), api('conversations')]);
    basket(a.cart);readyCart(true);
    setOrders(b.orders);
    recent(c);
    refresh(a.cart.version);
  }
  useEffect(() => {
    api('profile').catch(e => {
      if (location.hash !== '#login' && e.message === 'Sign in required') return api('demo', {});
      throw e;
    }).then(setP).catch(e => {
      if (e.message !== 'Sign in required') error(e);
    }).finally(() => load(false));
    const esc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') open('');
    };
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, []);
  useEffect(() => {
    if (!p) return;
    sync().catch(e=>{error(e);readyCart(true)});
    const es = new EventSource('/api/events');
    es.onmessage = e => {
      const next: Order[] = JSON.parse(e.data);
      const prior = knownOrderStatuses.current;
      const changed = next.find(order => prior[order.order_id] && prior[order.order_id] !== order.status);
      knownOrderStatuses.current = Object.fromEntries(next.map(order => [order.order_id, order.status]));
      setOrders(next);
      if (changed && currentPage.current === 'Genie') {
        chat(old => [...old, {
          role: 'assistant',
          mode: 'tracking',
          text: `Your order ${changed.order_id} is now ${changed.status.toLowerCase().replaceAll('_', ' ')}.`,
          order: changed
        }]);
      }
    };
    return () => es.close();
  }, [p]);
  useEffect(() => {
    if (messages.length && page === 'Genie' && scroll.current) {
      const pane=scroll.current
      const bubbles=pane.querySelectorAll('.bubble')
      const last=bubbles[bubbles.length-1]
      if(last)pane.scrollTop+=last.getBoundingClientRect().top-pane.getBoundingClientRect().top-16
    }
  }, [messages, progress, page]);
  const food = useQuery({
    queryKey: ['food', page, q, rid, p?.city, p?.diet, p?.budget, p?.allergens, page==='Favourites'?p?.favourites:null, revision],
    enabled: ready && !!p && !['Preferences', 'My orders'].includes(page) && !(page === 'Genie' && !!messages.length),
    queryFn: async () => {
      if (page === 'Favourites') return api('favourites');
      if (rid) return api('get_menu', {
        restaurant_id: rid, query: q
      });
      if (page === 'Discover') return api('search_restaurants', {
        query: q,
        limit: 20
      });
      const dishes: Dish[] = (await api('search_dishes', {
        limit: 120
      })).dishes;

      const preferred = hour < 11 ? ['dosa', 'idli', 'paratha'] : hour < 16 ? ['biryani', 'paneer', 'dosa'] : hour < 19 ? ['pav', 'chaat', 'dabeli'] : ['paneer', 'biryani', 'noodles'];
      const ranked = [...preferred.map(s=>dishes.find(d=>d.name.toLowerCase().includes(s))),...dishes].filter((d):d is Dish=>!!d)
      const groups=groupDishes(ranked)
      return {dishes:groups.slice(0,3).flatMap(g=>groups.length===1?g:[g[0]]),available:dishes}
    }
  });
  async function save(data: Profile) {
    const updated = await api('profile', data, 'PUT');
    setP(updated);
    if(location.hash==='#onboard') history.replaceState(null,'',location.pathname);
    setReview('');
    key('');
    notify(data.favourites.length!==p?.favourites.length?(data.favourites.length>(p?.favourites.length||0)?'Saved to favourites':'Removed from favourites'):'Preferences saved');
  }
  async function mutate(name: string, args: object = {}) {
    if (busy) return;
    wait(true);
    try {
      const result = await api(name, args);
      key(result.confirmation_id || '');
      setReview(result.confirmation_id ? name === 'place_order' ? 'Confirm again' : 'Confirm order' : '');
      if (result.order_id && name === 'place_order') {
        go('My orders');
        notify('Order placed');
      }
      if (name === 'reorder' || result.confirmation_id) open('cart');
      await sync();
    } catch (e) {
      setReview('');
      key('');
      error(e as Error);
      void sync().catch(error);
    } finally {
      wait(false);
    }
  }
  function change(d: Dish, n: number) {
    if (cart.items.some(x => x.id === d.id)) return mutate('edit_cart', {
      dish_id: d.id,
      operation: 'set',
      quantity: n
    });
    const replace = !!cart.items.length && cart.items[0].restaurant_id !== d.restaurant_id;
    const add=()=>mutate('add_to_cart',{dish_id:d.id,quantity:n,replace_cart:replace})
    if(replace)confirmWith({title:'Switch restaurants?',detail:'Adding '+d.name+' from '+d.restaurant_name+' will replace your cart from '+cart.items[0].restaurant_name+'.',label:'Replace cart',run:add})
    else add()
  }
  function cards(ds:Dish[],group=true){
    const groups=group?groupDishes(ds):ds.map(d=>[d])
    return <div className={'gridFood '+(groups.length===1?'single':groups.length===2?'pair':'')}>
      {groups.map(options=><Card key={options[0].id} options={options} cart={cart.items} change={change} favourites={p!.favourites} like={d=>save({
        ...p!, favourites:p!.favourites.includes(d.id)?p!.favourites.filter(k=>k!==d.id):[...p!.favourites,d.id]
      }).catch(error)}/>)}
    </div>
  }
  async function ask(s: string) {
    if (!s.trim() || busy) return;
    if(page!=='Genie')go('Genie');
    fail(''); log([]);
    type('');
    wait(true);
    key('');
    setReview('');
    status('Checking your preferences…');
    chat(old => [...old, {
      role: 'user',
      text: s
    }]);
    let partial = '';
    let completed=false
    try {
      await send(s, cid, event => {
        if(event.working) status(stepTitle(event.working)+'…');
        if(event.tool)log(old=>[...(old||[]),event.tool])
        if (event.delta) {
          partial += event.delta;
          status(partial);
        }
        if (event.done) {
          completed=true;session(event.conversation_id);
          chat(old => [...old, event.done]);
          status('');
        }
      });
      if(!completed)throw Error('Connection interrupted')
      await sync();
    } catch (e) {
      fail('Connection interrupted. Check your cart before retrying.');
      void sync().catch(error);
    } finally {
      wait(false);
      status('');
    }
  }
  function act(name: string, id: string) {
    const run=()=>mutate(name,{order_id:id})
    if(name==='cancel_order')confirmWith({title:'Cancel this order?',detail:'This will stop the simulated delivery for '+id+'.',label:'Cancel order',run})
    else run()
  }
  function tracking(o: Order) {
    return <Tracking key={o.order_id} order={orders.find(x => x.order_id === o.order_id) || o} act={act} />;
  }
  const account = <Account p={p} go={go} save={save} notify={notify} />;
  const notification = toast && <div role="status" className="toast">
    {toast}
  </div>;
  if (loading) return <div className="loading">
    <img src="/genie.svg" width="105" alt="Loading" />
  </div>;
  if (!p) return <main className="login">
    {account}
    {notification}
  </main>;
  const hasLimits=ready&&(cart.budget!==p.budget || cart.max_eta_minutes || cart.diet!==p.diet || cart.allergens.length>p.allergens.length)
  const count=cart.items.reduce((sum,d)=>sum+d.quantity,0)
  const discover=()=>go('Discover')
  const clear=()=>confirmWith({title:'Clear cart and request limits?',detail:'This removes all items and resets chat filters. Saved preferences stay in place.',label:'Clear cart',run:()=>mutate('edit_cart',{operation:'clear'})})
  const welcome = page === 'Genie' && !messages.length;
  const current = orders.find(o => !['CANCELLED', 'DELIVERED'].includes(o.status));
  return <div className={'shell ' + drawer}>
    {drawer && <button className="shade" aria-label="Close panel" onClick={() => open('')} />}
    <aside className="left">
      <button className="brand" onClick={fresh} disabled={busy}><img src="/mark.svg" alt=""/><strong>Twiggy <span>Genie</span></strong></button>
      <Button className="w-full" onClick={fresh} disabled={busy}><Plus />New chat</Button>
      <nav>
        <button className={page==='Genie'?'active':''} onClick={()=>go('Genie')}><Sparkles/>Ask Genie</button>
        {navigation.map(([v, I]) => <button key={v} className={page === v ? 'active' : ''} onClick={() => go(v)}>
          <I />
          {v}
        </button>)}
      </nav>
      <div className="label">Recent chats</div>
      <div className="recent">
        {!chats.length ? <p>Your conversations will appear here.</p> : chats.map(c => <button key={c.id} disabled={busy} className={cid === c.id && page === 'Genie' ? 'active' : ''} onClick={() => api('conversations/' + c.id).then(data => {
          session(c.id);
          chat(data);
          go('Genie');
        }).catch(error)}>
          <MessageCircle />
          <span>
            {c.title}
          </span>
        </button>)}
      </div>
      <nav>
        <button className={page==='Preferences'?'active':''} onClick={() => go('Preferences')}><SlidersHorizontal />Preferences</button>
      </nav>
      <button className="profile" onClick={() => go('Preferences')}>
        <b>
          {p.name[0].toUpperCase()}
        </b>
        <div>
          {p.name}
          <p>
            {p.email.endsWith('@demo.invalid') ? 'Demo account' : p.email}
          </p>
        </div>
        <ChevronRight />
      </button>
      {p.email.endsWith('@demo.invalid') && <button className="sign" onClick={() => {
        location.hash = 'login';
        api('logout', {}).then(() => location.reload()).catch(error);
      }}>Sign in or create account</button>}
    </aside>
    <main className="center">
      <header>
        <button className="hamb" aria-label="Open navigation" onClick={() => open('nav')}>
          <Menu />
        </button>
        <button className="location" onClick={() => go('Preferences')}>
          <MapPin/><span><small>Deliver to</small>{p.city}</span>
          <ChevronDown size={15} />
        </button>
        <button className="diet" onClick={() => go('Preferences')}>
          <Leaf size={16} />
          {p.diet === 'nonveg' ? 'All foods' : p.diet}
          <ChevronDown size={14} />
        </button>
        <button className="mobileCart" aria-label="Open cart" onClick={() => open('cart')}>
          <ShoppingBag />
          {count}
        </button>
      </header>
      <div ref={scroll} className="scroll">
        <div className="inner">
          {page === 'Genie' && current && !messages.some(m => m.order?.order_id === current.order_id) && <button className="safe mb-4" onClick={() => go('My orders')}><Timer />{current.status.replaceAll('_', ' ')} · Track order <ChevronRight /></button>}
          {welcome&&<Welcome p={p} cart={cart} items={food.data?.available||[]} ask={ask} discover={discover} meal={meal} hour={hour}/>}
          {page === 'Genie' && messages.map((m, i) => m.role === 'user' ? <div className="bubble" key={i}>
            {m.text}
          </div> : <div className="reply" key={i}>
            <div className="author"><img src="/mark.svg" alt=""/><b>Genie</b><small>{m.mode === 'gemini' ? 'Gemini' : m.mode === 'tracking' ? 'Live tracking' : m.mode === 'error' ? 'Offline' : 'Local rules'}</small>{'speechSynthesis' in window && <button aria-label="Read aloud" onClick={() => speak(m.text)}>
                <Volume2 />
              </button>}</div>
            <Activity trace={m.trace}/>
            <div className="answer">{m.text}</div>
            {m.preview&&<div className="track preview">
              <div className="row"><h3>{m.preview.items[0]?.restaurant_name}</h3><span>{m.preview.eta_minutes} min</span></div>
              {m.preview.items.map(d=><div key={d.id} className="orderHead"><Photo name={d.name}/><span>{d.quantity} × {d.name}</span><b>₹{d.price*d.quantity}</b></div>)}
              <p>{m.preview.address}, {m.preview.city}</p>
              <div className="row total"><b>Total</b><b>₹{m.preview.total}</b></div>
              {i===messages.length-1&&(cart.version===m.preview.version?<div className="row"><Button disabled={busy} onClick={()=>ask('yes')}>Confirm ₹{m.preview.total}</Button><button onClick={()=>ask('no')}>No thanks</button></div>:<p>Cart changed. Review again to confirm.</p>)}
            </div>}
            {m.order && tracking(m.order)}
            {!!m.cards?.length && cards(m.cards)}
            {i===messages.length-1&&!m.preview&&!m.order&&!busy&&<div className="chips follow">
              {!!m.cards?.length&&<button onClick={()=>ask('Show something cheaper')}>Something cheaper</button>}
              <button onClick={discover}>Browse restaurants <ArrowRight/></button>
              {!!cart.items.length&&!cart.error&&<button onClick={()=>ask('Review order')}>Review order</button>}
            </div>}
          </div>)}
          {progress&&page==='Genie'&&<div className="thinking" role="status"><div><img src="/mark.svg" alt="Genie"/><span>{progress}</span><b><i/><i/><i/></b></div><Activity trace={stages}/></div>}
          {failure&&<div className="problem" role="alert">{failure}</div>}
          {page === 'Preferences' && account}
          {page==='My orders'&&<>
            <div className="pageTitle"><h1>My orders</h1><p>Track live deliveries or reorder a favourite.</p></div>
            {orders.length?orders.map(tracking):<div className="empty"><img src="/bag.svg" alt=""/><h3>No orders yet</h3><button className="link" onClick={discover}>Explore restaurants <ArrowRight/></button></div>}
          </>}
          {page==='Favourites'&&<div className="pageTitle"><h1>Favourites</h1><p>Saved dishes that match your current preferences.</p></div>}
          {page==='Discover'&&<Discover city={p.city} rows={food.data?.restaurants||[]} query={q} search={search} menu={id=>{menu(id);scroll.current?.scrollTo(0,0)}} rid={rid} loading={food.isPending} failed={!!food.error}/>}
          {(welcome||['Discover','Favourites'].includes(page))&&<>
            {food.isPending?<div className="skeleton" role="status" aria-label="Loading options"/>:food.error?<div className="problem">Menu unavailable. <button onClick={()=>food.refetch()}>Try again</button></div>:food.data?.dishes?.length?cards(food.data.dishes,page!=='Favourites'):!food.data?.restaurants?.length||rid?<div className="empty">
              {page==='Favourites'?<Heart/>:<Search/>}
              <h3>{page==='Favourites'?'No matching favourites yet':'No matching dishes'}</h3>
              <p>{page==='Favourites'?'Tap the heart on a dish to save it here.':'Try a different search or check your active limits.'}</p>
              <button className="link" onClick={()=>page==='Favourites'?discover():q?search(''):rid?discover():go('Preferences')}>{page==='Favourites'?'Discover dishes':q?'Clear search':rid?'All restaurants':'View preferences'}</button>
            </div>:null}
          </>}
        </div>
      </div>
      {page === 'Genie' && <footer>
        <form onSubmit={e => {
          e.preventDefault();
          ask(text);
        }}>
          <Sparkles className="wand"/><textarea ref={field} rows={1} maxLength={1600} aria-label="Message Genie" placeholder="Ask Genie for a meal…" value={text} onChange={e => type(e.target.value)} onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              ask(text);
            }
          }} />
          <button type="button" aria-label={listening ? 'Stop voice input' : 'Voice input'} className={listening ? 'recording' : ''} onClick={() => {
            if (listening) stopVoice.current?.();
            else stopVoice.current = listen(type, notify, setListening);
          }}>
            <Mic />{listening && <span className="recordingDot" aria-hidden="true" />}
          </button>
          <button disabled={busy || !text.trim()} aria-label="Send" className="send">
            <ArrowUp />
          </button>
        </form>
        <p>Simulated orders · Check allergens before confirming</p>
      </footer>}
      {!!cart.items.length && <button className="stickyCart mobileCart" onClick={() => open('cart')}><ShoppingBag/>{count} {count===1?'item':'items'} · ₹{cart.total}<span>{cart.error?'Check cart':'View cart'} <ChevronRight/></span></button>}
    </main>
    <aside className="right">
      {!ready?<div className="skeleton mt-6" aria-label="Loading cart"/>:<Basket cart={cart} review={review} busy={busy} change={change} clear={clear} edit={()=>{key('');setReview('')}} discover={discover} preferences={()=>go('Preferences')} close={() => open('')} checkout={() => secret ? mutate('place_order', {
        confirmation_id: secret
      }) : mutate('preview_order')} />}
      {!cart.items.length && hasLimits && <button className="meta" onClick={() => mutate('edit_cart', {
        operation: 'clear'
      })}><RotateCcw />Reset request limits</button>}
    </aside>
    <dialog ref={dialog} onCancel={()=>confirmWith(undefined)}>
      {confirmAction&&<><h2>{confirmAction.title}</h2><p>{confirmAction.detail}</p><div className="row"><button onClick={()=>confirmWith(undefined)}>Go back</button><Button onClick={()=>{confirmAction.run();confirmWith(undefined)}}>{confirmAction.label}</Button></div></>}
    </dialog>
    {notification}
  </div>;
}
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={qc}>
    <App />
  </QueryClientProvider>);
