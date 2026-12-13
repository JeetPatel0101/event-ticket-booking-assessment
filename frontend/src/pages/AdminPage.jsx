import { useCallback, useEffect, useState } from 'react';
import { Armchair, BarChart3, CalendarDays, Eye, EyeOff, Mail, Pencil, Plus, Trash2, UsersRound } from 'lucide-react';
import { api } from '../api';
import { useAuth } from '../auth';
import EventFormModal from '../components/EventFormModal';
import Modal, { ErrorNote } from '../components/Modal';
import { useToast } from '../toast';
import { fmtDate, fmtTime, hasStarted, money, styleFor } from '../utils';
import AdminFeatures from '../components/AdminFeatures';

/** Admin console: add, update and delete events, and add seats. */
export default function AdminPage() {
  const toast = useToast();
  const { user: currentUser } = useAuth();
  const [tab, setTab] = useState('events');
  const [events, setEvents] = useState(null);
  const [users, setUsers] = useState(null);
  const [error, setError] = useState('');
  const [userError, setUserError] = useState('');
  const [form, setForm] = useState(null); // { event? }
  const [seatsFor, setSeatsFor] = useState(null);
  const [seats, setSeats] = useState(10);
  const [deleting, setDeleting] = useState(null);
  const [deletingUser, setDeletingUser] = useState(null);
  const [editingUser, setEditingUser] = useState(null);
  const [userForm, setUserForm] = useState({ name: '', email: '', role: 'user', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [userBusy, setUserBusy] = useState(null);
  const [modalError, setModalError] = useState('');

  const load = useCallback(async () => {
    try { setEvents(await api.searchEvents({ includePast: 'true' })); } catch (e) { setError(e.message); setEvents([]); }
  }, []);
  const loadUsers = useCallback(async () => {
    try { setUserError(''); setUsers(await api.listUsers()); } catch (e) { setUserError(e.message); setUsers([]); }
  }, []);
  useEffect(() => { load(); loadUsers(); }, [load, loadUsers]);

  const run = async (fn, success, close) => {
    setBusy(true); setModalError('');
    try { await fn(); toast(success); close(); load(); } catch (e) { setModalError(e.message); } finally { setBusy(false); }
  };

  const changeRole = async (id, role) => {
    setUserBusy(id);
    setUserError('');
    try { await api.setUserRole(id, role); toast(`User role changed to ${role}`); loadUsers(); }
    catch (e) { setUserError(e.message); }
    finally { setUserBusy(null); }
  };

  const removeUser = async () => {
    setUserBusy(deletingUser.id);
    setUserError('');
    try { await api.deleteUser(deletingUser.id); toast('User deleted'); setDeletingUser(null); loadUsers(); }
    catch (e) { setUserError(e.message); }
    finally { setUserBusy(null); }
  };

  const openUserEdit = (u) => {
    setEditingUser(u);
    setUserForm({ name: u.name, email: u.email, role: u.role, password: '' });
    setShowPassword(false);
    setModalError('');
  };

  const saveUser = async (e) => {
    e.preventDefault();
    setUserBusy(editingUser.id);
    setModalError('');
    try {
      await api.updateUser(editingUser.id, userForm);
      toast('User updated');
      setEditingUser(null);
      loadUsers();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setUserBusy(null);
    }
  };

  return (
    <main className="mx-auto max-w-6xl px-4 pb-16">
      <section className="reveal relative my-6 flex flex-wrap items-end justify-between gap-6 overflow-hidden rounded-[2rem] bg-gradient-to-br from-ink-900 via-ink-800 to-cobalt-700 px-6 py-8 text-white shadow-xl sm:px-10">
        <div className="hero-grid absolute inset-0 opacity-30" />
        <div className="relative">
          <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-marigold-400"><BarChart3 className="h-4 w-4" />Admin workspace</span>
          <h1 className="mt-3 text-4xl font-extrabold sm:text-5xl">Manage events</h1>
          <p className="mt-2 text-sm text-ink-300 sm:text-base">Create experiences, edit details, top up seats or remove events.</p>
        </div>
        <button className="btn-primary relative" onClick={() => setForm({})}><Plus className="h-4 w-4" />Add event</button>
      </section>
      <div className="mb-5 flex w-fit rounded-xl bg-white p-1 shadow-sm ring-1 ring-inset ring-ink-300/30">
        <button className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${tab === 'events' ? 'bg-ink-900 text-white shadow' : 'text-ink-500 hover:text-ink-900'}`} onClick={() => setTab('events')}><CalendarDays className="h-4 w-4" />Events</button>
        <button className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${tab === 'users' ? 'bg-ink-900 text-white shadow' : 'text-ink-500 hover:text-ink-900'}`} onClick={() => setTab('users')}><UsersRound className="h-4 w-4" />Users</button>
        <button className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold transition ${tab === 'features' ? 'bg-ink-900 text-white shadow' : 'text-ink-500 hover:text-ink-900'}`} onClick={() => setTab('features')}><BarChart3 className="h-4 w-4" />Analytics & tools</button>
      </div>

      {tab === 'events' && <>
      <ErrorNote message={error} />
      <div className="reveal-delay overflow-x-auto rounded-2xl border border-white/80 bg-white/95 shadow-ticket backdrop-blur">
        <table className="w-full min-w-[760px] text-left text-sm">
          <thead className="bg-paper text-ink-500"><tr>{['Event', 'Code', 'When', 'Price', 'Seats left', ''].map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr></thead>
          <tbody className="divide-y divide-paper">
            {events === null && <tr><td colSpan="6" className="p-8 text-center text-ink-500">Loading events…</td></tr>}
            {events?.length === 0 && <tr><td colSpan="6" className="p-8 text-center text-ink-500">No events yet. Add your first one.</td></tr>}
            {events?.map((e) => (
              <tr key={e.id} className={hasStarted(e.dateTime) ? 'text-ink-500' : ''}>
                <td className="px-4 py-3"><p className="font-semibold text-ink-900">{e.name}</p><p className="text-xs">{styleFor(e.category).emoji} {styleFor(e.category).label} · {e.venue}</p></td>
                <td className="px-4 py-3 font-medium">{e.code}</td>
                <td className="px-4 py-3">{fmtDate(e.dateTime)}<br /><span className="text-xs">{fmtTime(e.dateTime)}{hasStarted(e.dateTime) && ' · started'}</span></td>
                <td className="px-4 py-3">{money(e.price)}</td>
                <td className="px-4 py-3">{e.seatsAvailable === 0 ? <span className="rounded-md bg-rose-50 px-2 py-0.5 text-xs font-semibold text-rose-700">Sold out</span> : e.seatsAvailable}</td>
                <td className="px-4 py-3"><div className="flex justify-end gap-1">
                  <button className="rounded-lg p-2 hover:bg-cobalt-50" aria-label={`Add seats to ${e.name}`} title="Add seats" onClick={() => { setSeatsFor(e); setSeats(10); setModalError(''); }}><Armchair className="h-4 w-4" /></button>
                  <button className="rounded-lg p-2 hover:bg-cobalt-50" aria-label={`Edit ${e.name}`} title="Edit" onClick={() => setForm({ event: e })}><Pencil className="h-4 w-4" /></button>
                  <button className="rounded-lg p-2 text-rose-600 hover:bg-rose-50" aria-label={`Delete ${e.name}`} title="Delete" onClick={() => { setDeleting(e); setModalError(''); }}><Trash2 className="h-4 w-4" /></button>
                </div></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      </>}

      {tab === 'users' && <>
        <ErrorNote message={userError} />
        <div className="reveal-delay overflow-x-auto rounded-2xl border border-white/80 bg-white/95 shadow-ticket backdrop-blur">
          <table className="w-full min-w-[720px] text-left text-sm">
            <thead className="bg-paper text-ink-500"><tr>{['User', 'Role', 'Joined', ''].map((h) => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr></thead>
            <tbody className="divide-y divide-paper">
              {users === null && <tr><td colSpan="4" className="p-8 text-center text-ink-500">Loading users…</td></tr>}
              {users?.length === 0 && <tr><td colSpan="4" className="p-8 text-center text-ink-500">No users found.</td></tr>}
              {users?.map((u) => {
                const isSelf = u.id === currentUser.id;
                return (
                  <tr key={u.id}>
                    <td className="px-4 py-4"><p className="font-semibold text-ink-900">{u.name}{isSelf && <span className="ml-2 text-xs font-medium text-cobalt-600">(you)</span>}</p><p className="mt-1 flex items-center gap-1.5 text-xs text-ink-500"><Mail className="h-3.5 w-3.5" />{u.email}</p></td>
                    <td className="px-4 py-4">
                      <select aria-label={`Role for ${u.name}`} value={u.role} disabled={isSelf || userBusy === u.id} onChange={(e) => changeRole(u.id, e.target.value)} className="field !w-auto !py-2">
                        <option value="user">User</option><option value="admin">Admin</option>
                      </select>
                    </td>
                    <td className="px-4 py-4 text-ink-500">{fmtDate(u.created_at)}</td>
                    <td className="px-4 py-4"><div className="flex justify-end gap-1">
                      <button className="rounded-lg p-2 hover:bg-cobalt-50" aria-label={`Edit ${u.name}`} title="Edit user" disabled={userBusy === u.id} onClick={() => openUserEdit(u)}><Pencil className="h-4 w-4" /></button>
                      <button className="rounded-lg p-2 text-rose-600 hover:bg-rose-50 disabled:cursor-not-allowed disabled:opacity-40" disabled={isSelf || userBusy === u.id} aria-label={`Delete ${u.name}`} title={isSelf ? 'You cannot delete your own account' : 'Delete user'} onClick={() => { setDeletingUser(u); setUserError(''); }}><Trash2 className="h-4 w-4" /></button>
                    </div></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </>}

      {tab === 'features' && <AdminFeatures />}

      {form && <EventFormModal event={form.event} onClose={() => setForm(null)} onSaved={() => { setForm(null); load(); }} />}
      {seatsFor && (
        <Modal title="Add seats" onClose={() => setSeatsFor(null)}>
          <p className="text-sm text-ink-700"><strong>{seatsFor.name}</strong> currently has {seatsFor.seatsAvailable} seats left.</p>
          <label className="label mt-4" htmlFor="seats">Seats to add</label>
          <input id="seats" type="number" min="1" step="1" className="field" value={seats} onChange={(e) => setSeats(Number(e.target.value))} />
          <div className="mt-4"><ErrorNote message={modalError} /></div>
          <div className="mt-5 flex gap-3">
            <button className="btn-ghost flex-1" onClick={() => setSeatsFor(null)}>Cancel</button>
            <button className="btn-primary flex-1" disabled={busy} onClick={() => run(() => api.addSeats(seatsFor.id, seats), `Added ${seats} seats`, () => setSeatsFor(null))}>Add seats</button>
          </div>
        </Modal>
      )}
      {deleting && (
        <Modal title="Delete this event?" onClose={() => setDeleting(null)}>
          <p className="text-sm text-ink-700">“{deleting.name}” and all bookings made for it will be permanently removed.</p>
          <div className="mt-4"><ErrorNote message={modalError} /></div>
          <div className="mt-5 flex gap-3">
            <button className="btn-ghost flex-1" onClick={() => setDeleting(null)}>Keep event</button>
            <button className="btn-danger flex-1" disabled={busy} onClick={() => run(() => api.deleteEvent(deleting.id), 'Event deleted', () => setDeleting(null))}>Delete event</button>
          </div>
        </Modal>
      )}
      {deletingUser && (
        <Modal title="Delete this user?" onClose={() => setDeletingUser(null)}>
          <p className="text-sm text-ink-700">Delete <strong>{deletingUser.name}</strong>? Their account and bookings will be permanently removed.</p>
          <div className="mt-5 flex gap-3">
            <button className="btn-ghost flex-1" onClick={() => setDeletingUser(null)}>Keep user</button>
            <button className="btn-danger flex-1" disabled={userBusy === deletingUser.id} onClick={removeUser}>{userBusy === deletingUser.id ? 'Deleting…' : 'Delete user'}</button>
          </div>
        </Modal>
      )}
      {editingUser && (
        <Modal title={`Edit ${editingUser.name}`} onClose={() => setEditingUser(null)} wide>
          <form onSubmit={saveUser} className="grid gap-4 sm:grid-cols-2">
            <div><label className="label" htmlFor="user-name">Full name</label><input id="user-name" className="field" value={userForm.name} onChange={(e) => setUserForm({ ...userForm, name: e.target.value })} required /></div>
            <div><label className="label" htmlFor="user-email">Email</label><input id="user-email" type="email" className="field" value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} required /></div>
            <div><label className="label" htmlFor="user-role">Role</label><select id="user-role" className="field" value={userForm.role} disabled={editingUser.id === currentUser.id} onChange={(e) => setUserForm({ ...userForm, role: e.target.value })}><option value="user">User</option><option value="admin">Admin</option></select></div>
            <div>
              <label className="label" htmlFor="user-password">New password</label>
              <div className="relative">
                <input id="user-password" type={showPassword ? 'text' : 'password'} minLength={8} className="field pr-11" value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} placeholder="Leave blank to keep current" />
                <button type="button" className="absolute right-2 top-1/2 -translate-y-1/2 rounded-lg p-2 text-ink-500 hover:bg-cobalt-50 hover:text-cobalt-600" aria-label={showPassword ? 'Hide password' : 'Show password'} aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              <p className="mt-1 text-xs text-ink-500">At least 8 characters. Existing passwords are never displayed.</p>
            </div>
            <div className="sm:col-span-2"><ErrorNote message={modalError} /></div>
            <div className="flex gap-3 sm:col-span-2">
              <button type="button" className="btn-ghost flex-1" onClick={() => setEditingUser(null)}>Cancel</button>
              <button className="btn-primary flex-1" disabled={userBusy === editingUser.id}>{userBusy === editingUser.id ? 'Saving…' : 'Save changes'}</button>
            </div>
          </form>
        </Modal>
      )}
    </main>
  );
}
