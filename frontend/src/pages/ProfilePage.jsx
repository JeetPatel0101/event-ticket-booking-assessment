import { useEffect, useState } from 'react';
import { UserRound } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../auth';
import { ErrorNote } from '../components/Modal';
import { useToast } from '../toast';

export default function ProfilePage() {
  const { updateUser } = useAuth();
  const toast = useToast();
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ name: '', email: '', password: '' });
  const [error, setError] = useState('');

  useEffect(() => {
    api.myProfile().then((p) => {
      setProfile(p);
      setForm({ name: p.name, email: p.email, password: '' });
    }).catch((e) => setError(e.message));
  }, []);

  const save = async (e) => {
    e.preventDefault();
    setError('');
    try {
      const updated = await api.updateProfile(form);
      setProfile(updated);
      setForm({ ...form, password: '' });
      toast('Profile updated');
      updateUser({ id: updated.id, name: updated.name, email: updated.email, role: updated.role });
    } catch (err) { setError(err.message); }
  };

  return (
    <main className="mx-auto max-w-3xl px-4 py-8">
      <section className="rounded-[2rem] bg-ink-900 p-8 text-white">
        <UserRound className="h-8 w-8 text-marigold-400" />
        <h1 className="mt-3 text-4xl font-extrabold">My profile</h1>
        <p className="mt-2 text-ink-300">Update account details and review activity.</p>
      </section>
      {profile && (
        <div className="mt-6 grid gap-6 md:grid-cols-2">
          <form onSubmit={save} className="rounded-2xl bg-white p-6 shadow-ticket">
            <h2 className="font-display text-xl font-bold">Account details</h2>
            <label className="label mt-4" htmlFor="profile-name">Name</label>
            <input id="profile-name" className="field" value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })} required />
            <label className="label mt-4" htmlFor="profile-email">Email</label>
            <input id="profile-email" type="email" className="field" value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })} required />
            <label className="label mt-4" htmlFor="profile-password">New password</label>
            <input id="profile-password" type="password" minLength={8} className="field" value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })} placeholder="Leave blank to keep" />
            <ErrorNote message={error} />
            <button className="btn-primary mt-5 w-full">Save changes</button>
          </form>
          <div className="rounded-2xl bg-white p-6 shadow-ticket">
            <h2 className="font-display text-xl font-bold">Account activity</h2>
            <dl className="mt-5 space-y-4 text-sm">
              <div className="flex justify-between"><dt className="text-ink-500">Total bookings</dt><dd className="font-bold">{profile.activity.totalBookings}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-500">Active bookings</dt><dd className="font-bold">{profile.activity.activeBookings}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-500">Member since</dt><dd className="font-bold">{new Date(profile.createdAt).toLocaleDateString()}</dd></div>
              <div className="flex justify-between"><dt className="text-ink-500">Role</dt><dd className="font-bold capitalize">{profile.role}</dd></div>
            </dl>
          </div>
        </div>
      )}
      {!profile && <ErrorNote message={error} />}
    </main>
  );
}
