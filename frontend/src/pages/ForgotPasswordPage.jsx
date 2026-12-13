import { useState } from 'react';
import { api } from '../api';
import { ErrorNote } from '../components/Modal';

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const submit = async (e) => {
    e.preventDefault(); setError('');
    try { setMessage((await api.forgotPassword(email)).message); }
    catch (err) { setError(err.message); }
  };
  return (
    <main className="grid min-h-screen place-items-center px-4">
      <form onSubmit={submit} className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-ticket">
        <h1 className="text-3xl font-extrabold">Forgot password</h1>
        <p className="mt-2 text-sm text-ink-500">Enter your email to receive a secure reset link.</p>
        <label className="label mt-5" htmlFor="forgot-email">Email</label>
        <input id="forgot-email" type="email" className="field" value={email}
          onChange={(e) => setEmail(e.target.value)} required />
        <ErrorNote message={error} />
        {message && <p className="mt-4 text-sm font-medium text-emerald-700">{message}</p>}
        <button className="btn-primary mt-5 w-full">Send reset link</button>
      </form>
    </main>
  );
}
