import React, { useState } from 'react';
import type { Profile } from '../types';
import { Button } from '../components/ui/button';
import { api } from '../services/api';
export function Account({
  p,
  go,
  save,
  notify
}: {
  p: Profile | undefined;
  go: (page: string) => void;
  save: (p: Profile) => Promise<void>;
  notify: (s: string) => void;
}) {
  const [form, set] = useState(p!);
  const [token, show] = useState('');
  const [password, setPassword] = useState('');
  const [signup, toggle] = useState(false);
  const [busy, wait] = useState(false);
  const demo = p?.email.endsWith('@demo.invalid');
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    wait(true);
    try {
      if (!p) {
        await api(signup ? 'signup' : 'login', Object.fromEntries(new FormData(e.currentTarget)));
        location.hash = signup ? 'onboard' : '';
        location.reload();
      } else {
        if (!demo && form.email !== p.email) {
          await api('profile/email', { email: form.email, password }, 'PUT');
          setPassword('');
          show('');
        }
        await save(form);
        go('Genie');
      }
    } catch (e) {
      notify((e as Error).message);
    } finally {
      wait(false);
    }
  }
  return <form className="account" onSubmit={submit}>
    {!p ? <>
      <img width="92" src="/genie.svg" alt="" />
      <h1>
        {signup ? 'Create an account' : 'Welcome to Twiggy Genie'}
      </h1>
      {signup && <label>Name<input name="name" required /></label>}
      <label>Email<input type="email" name="email" required /></label>
      <label>Password<input type="password" minLength={8} name="password" required /></label>
      <Button disabled={busy}>
        {signup ? 'Sign up' : 'Sign in'}
      </Button>
      <Button type="button" variant="outline" onClick={() => api('demo', {}).then(() => location.reload()).catch(e => notify(e.message))}>Try a fresh demo</Button>
      <button type="button" onClick={() => toggle(!signup)}>
        {signup ? 'Already registered? Sign in' : 'Create an account'}
      </button>
    </> : <>
      <h1>Preferences</h1>
      <p>{demo ? 'Demo session' : p.email} · Simulated deliveries only</p>
      <label>Name<input required value={form.name} onChange={e => set({
          ...form,
          name: e.target.value
        })} /></label>
      {!demo && <label>Email<input type="email" required value={form.email}
        onChange={e => set({...form, email:e.target.value})} /></label>}
      {!demo && form.email !== p.email && <label>
        Current password
        <input type="password" required minLength={8} value={password}
          onChange={e => setPassword(e.target.value)} />
        <p>Changing email signs out other sessions and revokes your MCP tokens.</p>
      </label>}
      <label>City<select value={form.city} onChange={e => set({
          ...form,
          city: e.target.value,
          lat: null,
          lng: null,
          address: 'City centre'
        })}>
          {['Bengaluru', 'Delhi', 'Mumbai', 'Pune', 'Chennai', 'Hyderabad'].map(v => <option key={v}>
            {v}
          </option>)}
        </select></label>
      <label>Delivery address<input required value={form.address} onChange={e => set({
          ...form,
          address: e.target.value
        })} /></label>
      <div className="flex gap-3">
        {(['lat', 'lng'] as const).map(k => <label key={k}>
          {k === 'lat' ? 'Latitude' : 'Longitude'}
          <input type="number" step="any" placeholder="City centre" value={form[k] ?? ''} onChange={e => set({
            ...form,
            [k]: e.target.value === '' ? null : +e.target.value
          })} />
        </label>)}
      </div>
      <label>Default budget (₹)<input type="number" min="1" placeholder="No limit" value={form.budget ?? ''} onChange={e => set({
          ...form,
          budget: e.target.value ? +e.target.value : null
        })} /></label>
      <b>Diet</b>
      <div className="chips">
        {['veg', 'jain', 'eggetarian', 'nonveg'].map(v => <button type="button" key={v} className={form.diet === v ? 'active' : ''} onClick={() => set({
          ...form,
          diet: v
        })}>
          {v === 'nonveg' ? 'All foods' : v}
        </button>)}
      </div>
      <b>Exclude allergens</b>
      <div className="chips">
        {['peanut', 'tree_nut', 'gluten', 'egg', 'soy', 'shellfish', 'dairy'].map(v => <button type="button" key={v} className={form.allergens.includes(v) ? 'active' : ''} onClick={() => set({
          ...form,
          allergens: form.allergens.includes(v) ? form.allergens.filter(x => x !== v) : [...form.allergens, v]
        })}>
          {v.replace('_', ' ')}
        </button>)}
      </div>
      <Button disabled={busy}>Save preferences</Button>
      <details>
        <summary>Connect an MCP assistant</summary>
        <p>Bearer tokens last 24 hours. Keep them private.</p>
        <code>{location.origin}/mcp</code>
        <div className="chips my-3">
          <button type="button" onClick={() => api('tokens', {}).then(r => show(r.token)).catch(e => notify(e.message))}>Generate token</button>
          <button type="button" onClick={() => api('tokens', undefined, 'DELETE').then(() => {
            show('');
            notify('Tokens revoked');
          }).catch(e => notify(e.message))}>Revoke all</button>
        </div>
        {token && <input aria-label="New token" readOnly value={token} onFocus={e => e.target.select()} />}
      </details>
      <button type="button" onClick={() => api('logout', {}).then(() => {
        location.hash = 'login';
        location.reload();
      }).catch(e => notify(e.message))}>
        {demo ? 'Leave demo and sign in' : 'Sign out'}
      </button>
    </>}
  </form>;
}
