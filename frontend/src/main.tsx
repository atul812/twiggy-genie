import React, { useState, useEffect, useRef } from 'react';
import { createRoot } from 'react-dom/client';
import { QueryClient, QueryClientProvider, useQuery } from '@tanstack/react-query';
import { motion } from 'motion/react';
import { ArrowUp, Plus, Compass, ReceiptText, Heart, SlidersHorizontal, Menu, X, ShoppingBag, MapPin, ChevronDown, Flame, Timer, Leaf, Mic, Volume2, Search, ArrowLeft, MessageCircle, ChevronRight, Utensils, Sparkles, RotateCcw } from 'lucide-react';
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
const starters = [['Spicy under ₹300', Flame, 'Show spicy food under ₹300'], ['Within 30 min', Timer, 'Find food within 30 minutes'], ['Light & healthy', Leaf, 'Show me healthy options']] as const;
const hour = new Date().getHours(),
  meal = hour < 11 ? 'breakfast' : hour < 16 ? 'lunch' : hour < 19 ? 'a snack' : 'dinner';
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
    [progress, status] = useState('');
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
  const notify = (s: string) => {
    alert(s);
    setTimeout(() => alert(old => old === s ? '' : old), 3800);
  };
  const error = (e: Error) => notify(e.message);
  function go(s: string) {
    setPage(s);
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
    basket(a.cart);
    setOrders(b.orders);
    recent(c);
    refresh(i => i + 1);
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
    sync().catch(error);
    const es = new EventSource('/api/events');
    es.onmessage = e => setOrders(JSON.parse(e.data));
    return () => es.close();
  }, [p]);
  useEffect(() => {
    if (messages.length && page === 'Genie') scroll.current?.scrollTo({
      top: scroll.current.scrollHeight,
      behavior: 'smooth'
    });
  }, [messages, progress, page]);
  const food = useQuery({
    queryKey: ['food', page, q, rid, p?.city, revision],
    enabled: !!p && !['Preferences', 'My orders'].includes(page) && !(page === 'Genie' && !!messages.length),
    queryFn: async () => {
      if (page === 'Favourites') return api('favourites');
      if (rid) return api('get_menu', {
        restaurant_id: rid
      });
      if (page === 'Discover') return api('search_restaurants', {
        query: q,
        limit: 20
      });
      const dishes: Dish[] = (await api('search_dishes', {
        limit: 100
      })).dishes;
      const seen = new Set<string>();
      const preferred = hour < 11 ? ['dosa', 'idli', 'paratha'] : hour < 16 ? ['biryani', 'paneer', 'dosa'] : hour < 19 ? ['pav', 'chaat', 'dabeli'] : ['paneer', 'biryani', 'noodles'];
      const picks = [...preferred.map(s => dishes.find(d => d.name.toLowerCase().includes(s))), ...dishes].filter((d): d is Dish => {
        if (!d || seen.has(d.name.split(' (')[0])) return false;
        seen.add(d.name.split(' (')[0]);
        return true;
      });
      return {
        dishes: picks.slice(0, 3)
      };
    }
  });
  async function save(data: Profile) {
    const updated = await api('profile', data, 'PUT');
    setP(updated);
    setReview('');
    key('');
    notify('Preferences saved');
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
    if (replace && !confirm('Replace your cart with food from ' + d.restaurant_name + '?')) return;
    mutate('add_to_cart', {
      dish_id: d.id,
      quantity: n,
      replace_cart: replace
    });
  }
  function cards(ds: Dish[]) {
    return <div className="gridFood">
    {ds.map(d => <Card key={d.id} dish={d} n={cart.items.find(x => x.id === d.id)?.quantity || 0} change={n => change(d, n)} fav={p!.favourites.includes(d.id)} like={() => save({
        ...p!,
        favourites: p!.favourites.includes(d.id) ? p!.favourites.filter(k => k !== d.id) : [...p!.favourites, d.id]
      }).catch(error)} />)}
  </div>;
  }
  async function ask(s: string) {
    if (!s.trim() || busy) return;
    go('Genie');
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
    try {
      await send(s, cid, event => {
        if (event.working) status(event.working.replaceAll('_', ' ') + '…');
        if (event.delta) {
          partial += event.delta;
          status(partial);
        }
        if (event.done) {
          session(event.conversation_id);
          chat(old => [...old, event.done]);
          status('');
        }
      });
      await sync();
    } catch (e) {
      error(e as Error);
    } finally {
      wait(false);
      status('');
    }
  }
  function act(name: string, id: string) {
    if (name !== 'cancel_order' || confirm('Cancel this order?')) mutate(name, {
      order_id: id
    });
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
  const welcome = page === 'Genie' && !messages.length;
  const current = orders.find(o => !['CANCELLED', 'DELIVERED'].includes(o.status));
  return <div className={'shell ' + drawer}>
    {drawer && <button className="shade" aria-label="Close panel" onClick={() => open('')} />}
    <aside className="left">
      <button className="brand" onClick={fresh}><img src="/genie.svg" alt="" />Twiggy <span>Genie</span></button>
      <Button className="w-full" onClick={fresh} disabled={busy}><Plus />New chat</Button>
      <nav>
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
        <button onClick={() => go('Preferences')}><SlidersHorizontal />Preferences</button>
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
        <button onClick={() => go('Preferences')}>
          <MapPin color="#ff5a1f" />
          {p.city}
          <ChevronDown size={15} />
        </button>
        <button className="diet" onClick={() => go('Preferences')}>
          <Leaf size={16} />
          {p.diet === 'nonveg' ? 'All foods' : p.diet}
          <ChevronDown size={14} />
        </button>
        <button className="mobileCart" aria-label="Open cart" onClick={() => open('cart')}>
          <ShoppingBag />
          {cart.items.length}
        </button>
      </header>
      <div ref={scroll} className="scroll">
        <div className="inner">
          {page === 'Genie' && current && !messages.some(m => m.order?.order_id === current.order_id) && <button className="safe mb-4" onClick={() => go('My orders')}><Timer />{current.status.replaceAll('_', ' ')} · Track order <ChevronRight /></button>}
          {welcome && <motion.div initial={{
            opacity: 0,
            y: 8
          }} animate={{
            opacity: 1,
            y: 0
          }} className="welcome">
            <img className="mascot" src="/genie.svg" alt="Genie" />
            <p>Good {hour < 12 ? 'morning' : hour < 17 ? 'afternoon' : 'evening'}{p.name === 'Guest' ? '' : ', ' + p.name}!</p>
            <h1>What are you <em>craving?</em></h1>
            <div className="chips justify-center">
              {starters.map(([v, I, s]) => <button key={v} onClick={() => ask(s)}>
                <I />
                {v}
              </button>)}
            </div>
            <div className="row heading">
              <h2>Ideas for {meal}</h2>
              <button onClick={() => go('Discover')}>See all <ChevronRight /></button>
            </div>
          </motion.div>}
          {page === 'Genie' && messages.map((m, i) => m.role === 'user' ? <div className="bubble" key={i}>
            {m.text}
          </div> : <div className="reply" key={i}>
            <div className="meta"><img src="/genie.svg" width="36" alt="" />Genie · {m.mode === 'gemini' ? 'Gemini' : m.mode === 'error' ? 'Offline' : 'Local rules'}{'speechSynthesis' in window && <button aria-label="Read aloud" onClick={() => speak(m.text)}>
                <Volume2 />
              </button>}</div>
            {!!m.trace?.length && <details>
              <summary>{m.trace.length} tool calls</summary>
              {m.trace.map((t, j) => <p key={j}>{t.name} · {t.ms} ms · {t.result}</p>)}
            </details>}
            <div className="my-3">
              {m.text}
            </div>
            {m.preview && <div className="track">
              {m.preview.items.map(d => <div key={d.id} className="row">{d.quantity} × {d.name}<b>₹{d.price * d.quantity}</b></div>)}
              <p>{m.preview.eta_minutes} min · ₹{m.preview.total}</p>
              {i === messages.length - 1 && <div className="chips mt-3">
                <button onClick={() => ask('yes')}>Confirm ₹{m.preview.total}</button>
                <button onClick={() => ask('no')}>No thanks</button>
              </div>}
            </div>}
            {m.order && tracking(m.order)}
            {!!m.cards?.length && cards(m.cards)}
          </div>)}
          {progress && page === 'Genie' && <div className="meta animate-pulse">
            <Sparkles />
            {progress}
          </div>}
          {page === 'Preferences' && account}
          {page === 'My orders' && <>
            <h1>My orders</h1>
            <p>Cancel before preparation starts, within 25 seconds.</p>
            {orders.length ? orders.map(tracking) : <p className="mt-6">Your first order will appear here.</p>}
          </>}
          {page === 'Favourites' && <h1 className="mb-6">Favourites</h1>}
          {page === 'Discover' && <>
            {rid ? <button className="meta mb-3" onClick={() => menu('')}><ArrowLeft />Restaurants</button> : null}
            <h1>
              {rid ? food.data?.restaurants?.[0]?.name : 'Discover restaurants'}
            </h1>
            {!rid && <label className="search">
              <Search />
              <input value={q} onChange={e => search(e.target.value)} placeholder="Search dishes, restaurants or cuisines" />
            </label>}
            {!rid && food.data?.restaurants?.map((r: Restaurant) => <button className="restaurant" key={r.id} onClick={() => {
              menu(r.id);
              scroll.current?.scrollTo(0, 0);
            }}>
              <Photo name={r.matches[0].name} />
              <div>
                <b>
                  {r.name}
                </b>
                <p>{r.cuisine} · ★ {r.rating} · From {r.eta_minutes} min</p>
              </div>
              <ChevronRight />
            </button>)}
          </>}
          {(welcome || ['Discover', 'Favourites'].includes(page)) && <>
            {food.isFetching ? <div className="skeleton animate-pulse" /> : food.error ? <button onClick={() => food.refetch()}>Retry loading menu</button> : food.data?.dishes?.length ? cards(food.data.dishes) : !food.data?.restaurants?.length || rid ? <p className="mt-5">
              {page === 'Favourites' ? 'Tap a heart to save a dish. Only matching favourites appear here.' : 'No matches within your preferences.'}
            </p> : null}
          </>}
        </div>
      </div>
      {page === 'Genie' && <footer>
        <form onSubmit={e => {
          e.preventDefault();
          ask(text);
        }}>
          <textarea ref={field} rows={1} maxLength={1600} aria-label="Message Genie" placeholder="Tell Genie what you’re craving…" value={text} onChange={e => type(e.target.value)} onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault();
              ask(text);
            }
          }} />
          <button type="button" aria-label="Voice input" onClick={() => listen(type, notify)}>
            <Mic />
          </button>
          <button disabled={busy || !text.trim()} aria-label="Send" className="send">
            <ArrowUp />
          </button>
        </form>
        <p>Simulated orders · Check allergens before confirming</p>
      </footer>}
      {!!cart.items.length && <button className="stickyCart mobileCart" onClick={() => open('cart')}>View cart · ₹{cart.total}<ShoppingBag /></button>}
    </main>
    <aside className="right">
      <Basket cart={cart} review={review} busy={busy} change={change} clear={() => confirm('Clear cart and request limits?') && mutate('edit_cart', {
        operation: 'clear'
      })} close={() => open('')} checkout={() => secret ? mutate('place_order', {
        confirmation_id: secret
      }) : mutate('preview_order')} />
      {!cart.items.length && (cart.budget || cart.max_eta_minutes || cart.diet !== p.diet || cart.allergens.length > p.allergens.length) && <button className="meta" onClick={() => mutate('edit_cart', {
        operation: 'clear'
      })}><RotateCcw />Reset request limits</button>}
    </aside>
    {notification}
  </div>;
}
createRoot(document.getElementById('root')!).render(<QueryClientProvider client={qc}>
    <App />
  </QueryClientProvider>);
