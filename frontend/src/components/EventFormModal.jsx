import { useState } from 'react';
import Modal, { ErrorNote } from './Modal';
import { api } from '../api';
import { useToast } from '../toast';
import { CATEGORIES, styleFor, toLocalInput } from '../utils';

const blank = {
  code: '', name: '', venue: '', venueMapUrl: '', category: 'concert',
  dateTime: '', price: '', seatsAvailable: '',
};

/** Create (no `event` prop) or edit an event. */
export default function EventFormModal({ event, onClose, onSaved }) {
  const toast = useToast();
  const editing = Boolean(event);
  const [form, setForm] = useState(editing ? { ...event, dateTime: toLocalInput(event.dateTime) } : blank);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError('');
    try {
      const body = {
        code: form.code, name: form.name, venue: form.venue,
        venueMapUrl: (form.venueMapUrl || '').trim() || null,
        category: form.category,
        dateTime: form.dateTime ? new Date(form.dateTime).toISOString() : '',
        price: form.price === '' ? undefined : Number(form.price),
        seatsAvailable: form.seatsAvailable === '' ? undefined : Number(form.seatsAvailable),
      };
      if (editing) await api.updateEvent(event.id, body); else await api.createEvent(body);
      toast(editing ? 'Changes saved' : 'Event created');
      onSaved();
    } catch (err) { setError(err.message); } finally { setBusy(false); }
  };

  return (
    <Modal title={editing ? 'Edit event' : 'Add event'} onClose={onClose} wide>
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <div><label className="label" htmlFor="f-code">Event code</label><input id="f-code" className="field" value={form.code} onChange={set('code')} placeholder="CON-101" required /></div>
        <div><label className="label" htmlFor="f-cat">Category</label>
          <select id="f-cat" className="field" value={form.category} onChange={set('category')}>{CATEGORIES.map((c) => <option key={c} value={c}>{styleFor(c).label}</option>)}</select></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="f-name">Name</label><input id="f-name" className="field" value={form.name} onChange={set('name')} required /></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="f-venue">Venue</label><input id="f-venue" className="field" value={form.venue} onChange={set('venue')} required /></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="f-map">Google Maps link (optional)</label><input id="f-map" type="url" className="field" value={form.venueMapUrl || ''} onChange={set('venueMapUrl')} placeholder="https://maps.google.com/..." /></div>
        <div className="sm:col-span-2"><label className="label" htmlFor="f-date">Date and time</label><input id="f-date" type="datetime-local" className="field" value={form.dateTime} onChange={set('dateTime')} required /></div>
        <div><label className="label" htmlFor="f-price">Ticket price (INR)</label><input id="f-price" type="number" min="0" step="0.01" className="field" value={form.price} onChange={set('price')} required /></div>
        <div><label className="label" htmlFor="f-seats">Seats available</label><input id="f-seats" type="number" min="0" step="1" className="field" value={form.seatsAvailable} onChange={set('seatsAvailable')} required /></div>
        <div className="sm:col-span-2"><ErrorNote message={error} /></div>
        <div className="flex gap-3 sm:col-span-2">
          <button type="button" className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
          <button className="btn-primary flex-1" disabled={busy}>{busy ? 'Saving…' : editing ? 'Save changes' : 'Create event'}</button>
        </div>
      </form>
    </Modal>
  );
}
