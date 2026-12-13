import { useCallback, useEffect, useState } from 'react';
import { api } from '../api';
import { ErrorNote } from './Modal';
import { useToast } from '../toast';
import TicketScanner from './TicketScanner';

export default function AdminFeatures() {
  const toast = useToast();
  const [analytics, setAnalytics] = useState(null);
  const [audit, setAudit] = useState([]);
  const [promos, setPromos] = useState([]);
  const [ticketCode, setTicketCode] = useState('');
  const [ticket, setTicket] = useState(null);
  const [scanning, setScanning] = useState(false);
  const [form, setForm] = useState({ code: '', kind: 'percent', value: 10, maxUses: 100, expiresAt: '' });
  const [error, setError] = useState('');

  const load = async () => {
    try {
      const [a, l, p] = await Promise.all([api.analytics(), api.auditLog(), api.listPromos()]);
      setAnalytics(a); setAudit(l); setPromos(p);
    } catch (e) { setError(e.message); }
  };
  useEffect(() => { load(); }, []);

  const createPromo = async (e) => {
    e.preventDefault(); setError('');
    try {
      await api.createPromo({ ...form, expiresAt: form.expiresAt || undefined });
      setForm({ code: '', kind: 'percent', value: 10, maxUses: 100, expiresAt: '' });
      toast('Promo code created');
      load();
    } catch (err) { setError(err.message); }
  };

  const verify = async () => {
    setError('');
    try { setTicket(await api.verifyTicket(ticketCode)); }
    catch (err) { setError(err.message); setTicket(null); }
  };

  const onScan = useCallback((code) => {
    setTicketCode(code);
    setScanning(false);
    api.verifyTicket(code).then(setTicket).catch((e) => { setError(e.message); setTicket(null); });
  }, []);

  return (
    <div className="space-y-6">
      <ErrorNote message={error} />
      {analytics && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Revenue', `₹${analytics.revenue.toFixed(2)}`],
            ['Tickets sold', analytics.ticketsSold],
            ['Upcoming events', analytics.upcomingEvents],
            ['Occupancy', `${analytics.occupancy}%`],
          ].map(([label, value]) => (
            <div key={label} className="rounded-2xl bg-white p-5 shadow-ticket"><p className="text-sm text-ink-500">{label}</p><p className="mt-1 text-3xl font-extrabold">{value}</p></div>
          ))}
        </div>
      )}
      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={createPromo} className="rounded-2xl bg-white p-6 shadow-ticket">
          <h2 className="font-display text-xl font-bold">Create promo code</h2>
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <input className="field" aria-label="Promo code" placeholder="Code" value={form.code}
              onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} required />
            <select className="field" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
              <option value="percent">Percentage</option><option value="fixed">Fixed amount</option>
            </select>
            <input className="field" type="number" min="0" aria-label="Promo value" value={form.value}
              onChange={(e) => setForm({ ...form, value: Number(e.target.value) })} required />
            <input className="field" type="number" min="1" aria-label="Maximum uses" value={form.maxUses}
              onChange={(e) => setForm({ ...form, maxUses: Number(e.target.value) })} required />
            <input className="field sm:col-span-2" type="datetime-local" aria-label="Expiry"
              value={form.expiresAt} onChange={(e) => setForm({ ...form, expiresAt: e.target.value })} />
          </div>
          <button className="btn-primary mt-4">Create promo</button>
        </form>
        <div className="rounded-2xl bg-white p-6 shadow-ticket">
          <h2 className="font-display text-xl font-bold">Verify entry ticket</h2>
          <div className="mt-4 flex gap-2">
            <input className="field" placeholder="Ticket code" value={ticketCode} onChange={(e) => setTicketCode(e.target.value)} />
            <button className="btn-ghost" onClick={verify}>Verify</button>
          </div>
          <button className="btn-ghost mt-3" onClick={() => setScanning(!scanning)}>
            {scanning ? 'Close camera' : 'Scan QR code'}
          </button>
          {scanning && <TicketScanner onScan={onScan} />}
          {ticket && <div className={`mt-4 rounded-xl p-4 ${ticket.valid ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>
            <p className="font-bold">{ticket.valid ? 'Valid ticket' : 'Ticket cancelled'}</p>
            <p className="text-sm">{ticket.event.name} · {ticket.tickets} ticket(s)</p>
          </div>}
        </div>
      </div>
      <div className="rounded-2xl bg-white p-6 shadow-ticket">
        <h2 className="font-display text-xl font-bold">Promo codes</h2>
        <div className="mt-4 space-y-2">{promos.map((p) =>
          <div key={p.id} className="flex justify-between rounded-xl bg-paper p-3 text-sm">
            <span className="font-mono font-bold">{p.code}</span>
            <span>{p.kind === 'percent' ? `${p.value}%` : `₹${p.value}`} · {p.usedCount}/{p.maxUses} used</span>
          </div>)}</div>
      </div>
      <div className="rounded-2xl bg-white p-6 shadow-ticket">
        <h2 className="font-display text-xl font-bold">Audit log</h2>
        <div className="mt-4 max-h-80 overflow-auto">
          {audit.map((a) => <div key={a.id} className="border-b border-paper py-3 text-sm">
            <span className="font-semibold">{a.actorName || 'System'}</span> · {a.action} · {a.entityType} #{a.entityId}
            <p className="text-xs text-ink-500">{new Date(a.createdAt).toLocaleString()}</p>
          </div>)}
        </div>
      </div>
    </div>
  );
}
