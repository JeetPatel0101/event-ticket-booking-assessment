import { useState } from 'react';
import { useParams } from 'react-router-dom';
import { api } from '../api';
import { ErrorNote } from '../components/Modal';

export default function PasswordResetPage() {
  const { token } = useParams();
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const submit = async (e) => {
    e.preventDefault(); setError('');
    try { setMessage((await api.resetPassword(token, password)).message); }
    catch (err) { setError(err.message); }
  };
  return (
    <main className="grid min-h-screen place-items-center px-4">
      <form onSubmit={submit} className="w-full max-w-sm rounded-2xl bg-white p-6 shadow-ticket">
        <h1 className="text-3xl font-extrabold">Reset password</h1>
        <label className="label mt-5" htmlFor="reset-password">New password</label>
        <input id="reset-password" type="password" minLength={8} className="field" value={password}
          onChange={(e) => setPassword(e.target.value)} required />
        <ErrorNote message={error} />
        {message && <p className="mt-4 text-sm font-medium text-emerald-700">{message}</p>}
        <button className="btn-primary mt-5 w-full">Update password</button>
      </form>
    </main>
  );
}
