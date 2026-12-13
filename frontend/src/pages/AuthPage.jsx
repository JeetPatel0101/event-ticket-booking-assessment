import { useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, Sparkles, Ticket } from 'lucide-react';
import { useAuth } from '../auth';
import { ErrorNote } from '../components/Modal';

/** Split-screen login / register. Left: brand panel styled as a ticket; right: the form. */
export default function AuthPage({ mode, adminSecret }) {
  const { login, register, adminLinkLogin } = useAuth();
  const isLogin = mode === 'login';
  const isAdminLogin = mode === 'admin';
  const isRegister = mode === 'register';
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      if (isAdminLogin) await adminLinkLogin(adminSecret, { email: form.email, password: form.password });
      else await (isLogin ? login({ email: form.email, password: form.password }) : register(form));
    }
    catch (err) { setError(err.message); setBusy(false); }
  };

  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <section className="hero-grid relative hidden flex-col justify-between overflow-hidden bg-ink-900 p-12 text-white lg:flex">
        <div className="hero-glow absolute -right-24 top-1/4 h-96 w-96" />
        <div className="flex items-center gap-2 font-display text-2xl font-extrabold">
          <span className="grid h-9 w-9 place-items-center rounded-lg bg-marigold-500 text-ink-900"><Ticket className="h-5 w-5" /></span>BookMySeat
        </div>
        <div className="max-w-md">
          <span className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-semibold text-marigold-400"><Sparkles className="h-3.5 w-3.5" />Live experiences, one click away</span>
          <h1 className="font-display text-5xl font-extrabold leading-[1.05]">Your seat is<br /><span className="text-marigold-400">waiting.</span></h1>
          <p className="mt-4 text-lg text-ink-300">Browse concerts, conferences, matches and plays. Pick your tickets and you are in.</p>
        </div>
        <div className="relative max-w-sm" aria-hidden="true">
          <div className="float-slow rounded-2xl bg-white p-5 text-ink-900 shadow-2xl">
            <p className="text-xs font-semibold text-cobalt-600">Concert</p>
            <p className="font-display text-xl font-bold">Neon Skyline Live</p>
            <p className="text-sm text-ink-500">Riverfront Arena · Sat 19:00</p>
            <div className="stub-divider my-4" />
            <div className="flex items-end justify-between"><span className="font-display text-2xl font-extrabold">₹59.00</span><span className="rounded-lg bg-cobalt-500 px-3 py-1.5 text-sm font-semibold text-white">2 tickets</span></div>
          </div>
        </div>
      </section>
      <section className="flex items-center justify-center px-6 py-12">
        <form onSubmit={submit} className="w-full max-w-sm space-y-4">
          <div className="mb-6 flex items-center gap-2 font-display text-xl font-extrabold lg:hidden">
            <span className="grid h-8 w-8 place-items-center rounded-lg bg-marigold-500"><Ticket className="h-5 w-5" /></span>BookMySeat
          </div>
          <h2 className="text-3xl font-extrabold">{isAdminLogin ? 'Admin sign in' : isLogin ? 'Welcome back' : 'Create your account'}</h2>
          <p className="text-sm text-ink-500">{isAdminLogin ? 'Use your authorized admin credentials to continue.' : isLogin ? 'Log in to book tickets and manage your bookings.' : 'It takes a few seconds. No payment details needed.'}</p>
          {isRegister && <div><label className="label" htmlFor="name">Full name</label><input id="name" className="field" value={form.name} onChange={set('name')} autoComplete="name" required /></div>}
          <div><label className="label" htmlFor="email">Email</label><input id="email" type="email" className="field" value={form.email} onChange={set('email')} autoComplete="email" required /></div>
          <div><label className="label" htmlFor="password">Password</label><input id="password" type="password" className="field" value={form.password} onChange={set('password')} minLength={isRegister ? 8 : undefined} autoComplete={isRegister ? 'new-password' : 'current-password'} required />
            {isRegister && <p className="mt-1 text-xs text-ink-500">At least 8 characters.</p>}</div>
          <ErrorNote message={error} />
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? 'Please wait…' : isAdminLogin ? 'Sign in as admin' : isLogin ? 'Log in' : 'Create account'}<ArrowRight className="h-4 w-4" /></button>
          {!isAdminLogin && (
            <>
              {isLogin && <p className="text-center text-sm"><Link to="/forgot-password" className="font-semibold text-cobalt-600 hover:underline">Forgot password?</Link></p>}
              <p className="text-center text-sm text-ink-500">
                {isLogin ? 'New here? ' : 'Already have an account? '}
                <Link to={isLogin ? '/register' : '/login'} className="font-semibold text-cobalt-600 hover:underline">{isLogin ? 'Create an account' : 'Log in'}</Link>
              </p>
            </>
          )}
        </form>
      </section>
    </main>
  );
}
