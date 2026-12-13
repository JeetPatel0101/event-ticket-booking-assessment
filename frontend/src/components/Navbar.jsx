import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { LogOut, Menu, Settings2, Ticket, X } from 'lucide-react';
import { useAuth } from '../auth';

export default function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const link = ({ isActive }) =>
    `rounded-xl px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-white text-ink-900 shadow-sm' : 'text-ink-300 hover:bg-white/10 hover:text-white'}`;
  const items = (
    <>
      <NavLink to="/" end className={link} onClick={() => setOpen(false)}>Events</NavLink>
      <NavLink to="/bookings" className={link} onClick={() => setOpen(false)}>My bookings</NavLink>
      <NavLink to="/profile" className={link} onClick={() => setOpen(false)}>Profile</NavLink>
      {isAdmin && (
        <NavLink to="/admin" className={link} onClick={() => setOpen(false)}>
          <span className="inline-flex items-center gap-1.5"><Settings2 className="h-4 w-4" />Manage events</span>
        </NavLink>
      )}
    </>
  );
  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-ink-900/95 shadow-lg backdrop-blur-xl">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
        <NavLink to="/" className="flex items-center gap-2 font-display text-xl font-extrabold text-white">
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-marigold-400 to-marigold-500 text-ink-900 shadow-lg shadow-marigold-500/20"><Ticket className="h-5 w-5" /></span>
          <span>BookMy<span className="text-marigold-400">Seat</span></span>
        </NavLink>
        <nav className="hidden items-center gap-1 md:flex">{items}</nav>
        <div className="hidden items-center gap-3 md:flex">
          <span className="text-sm text-ink-300">{user.name}{isAdmin && <span className="ml-2 rounded-md bg-marigold-500 px-1.5 py-0.5 text-xs font-semibold text-ink-900">Admin</span>}</span>
          <button onClick={logout} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-medium text-ink-300 hover:bg-white/10 hover:text-white">
            <LogOut className="h-4 w-4" />Log out
          </button>
        </div>
        <button className="rounded-lg p-2 text-white md:hidden" aria-label="Toggle menu" aria-expanded={open} onClick={() => setOpen(!open)}>
          {open ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
        </button>
      </div>
      {open && (
        <div className="border-t border-white/10 px-4 pb-4 pt-2 md:hidden">
          <nav className="flex flex-col gap-1">{items}</nav>
          <button onClick={logout} className="mt-2 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-ink-300 hover:bg-white/10"><LogOut className="h-4 w-4" />Log out ({user.name})</button>
        </div>
      )}
    </header>
  );
}
