import { useState } from 'react';
import { Minus, Plus } from 'lucide-react';
import Modal, { ErrorNote } from './Modal';
import { api } from '../api';
import { useToast } from '../toast';
import { fmtDate, fmtTime, money } from '../utils';
import VenueLink from './VenueLink';

/** Lets the user choose a ticket quantity (1..seats available) and shows the running total. */
export default function BookModal({ event, onClose, onBooked }) {
  const toast = useToast();
  const [tickets, setTickets] = useState(1);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [promoCode, setPromoCode] = useState('');
  const [discount, setDiscount] = useState(0);
  const max = event.seatsAvailable;
  const clamp = (n) => Math.min(max, Math.max(1, Number.isNaN(n) ? 1 : n));

  const submit = async () => {
    setBusy(true); setError('');
    try {
      const booking = await api.book(event.id, tickets, promoCode || undefined);
      toast(`Booked ${booking.tickets} ticket${booking.tickets > 1 ? 's' : ''} for ${event.name}`);
      onBooked();
    } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  const applyPromo = async () => {
    setError('');
    try {
      const result = await api.validatePromo(promoCode, event.price * tickets);
      setDiscount(result.discount);
    } catch (e) { setError(e.message); setDiscount(0); }
  };

  return (
    <Modal title="Book tickets" onClose={onClose}>
      <div className="rounded-2xl bg-paper p-4">
        <p className="font-display text-lg font-bold">{event.name}</p>
        <VenueLink venue={event.venue} mapUrl={event.venueMapUrl} className="text-sm text-ink-500" />
        <p className="text-sm text-ink-500">{fmtDate(event.dateTime)} at {fmtTime(event.dateTime)}</p>
      </div>
      <div className="mt-5 flex items-center justify-between">
        <div>
          <label htmlFor="tickets" className="label !mb-0">Number of tickets</label>
          <p className="text-xs text-ink-500">{max} available at {money(event.price)} each</p>
        </div>
        <div className="flex items-center gap-1 rounded-xl ring-1 ring-inset ring-ink-300/70">
          <button type="button" aria-label="Fewer tickets" className="rounded-l-xl p-2.5 hover:bg-paper disabled:opacity-40" disabled={tickets <= 1} onClick={() => setTickets(clamp(tickets - 1))}><Minus className="h-4 w-4" /></button>
          <input id="tickets" type="number" min="1" max={max} value={tickets} onChange={(e) => setTickets(clamp(parseInt(e.target.value, 10)))}
            className="w-12 border-0 bg-transparent p-0 text-center font-display text-lg font-bold focus:ring-0" />
          <button type="button" aria-label="More tickets" className="rounded-r-xl p-2.5 hover:bg-paper disabled:opacity-40" disabled={tickets >= max} onClick={() => setTickets(clamp(tickets + 1))}><Plus className="h-4 w-4" /></button>
        </div>
      </div>
      <div className="stub-divider my-5" />
      <div className="flex gap-2">
        <input className="field" aria-label="Promo code" placeholder="Promo code" value={promoCode}
          onChange={(e) => { setPromoCode(e.target.value.toUpperCase()); setDiscount(0); }} />
        <button className="btn-ghost" type="button" onClick={applyPromo}>Apply</button>
      </div>
      {discount > 0 && <p className="mt-2 text-sm font-medium text-emerald-700">Discount applied: {money(discount)}</p>}
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-ink-700">Total</span>
        <span className="font-display text-3xl font-extrabold">{money(Math.max(0, Math.round((event.price * tickets - discount) * 100) / 100))}</span>
      </div>
      <div className="mt-4"><ErrorNote message={error} /></div>
      <div className="mt-5 flex gap-3">
        <button className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
        <button className="btn-primary flex-1" onClick={submit} disabled={busy}>{busy ? 'Booking…' : 'Confirm booking'}</button>
      </div>
    </Modal>
  );
}
