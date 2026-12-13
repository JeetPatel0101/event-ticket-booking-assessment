import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, Download, MapPin, TicketX } from 'lucide-react';
import { QRCodeCanvas, QRCodeSVG } from 'qrcode.react';
import { api } from '../api';
import Modal, { ErrorNote } from '../components/Modal';
import { useToast } from '../toast';
import { fmtDate, fmtTime, money, styleFor } from '../utils';
import VenueLink from '../components/VenueLink';

const ticketCodesFor = (booking) => booking.ticketCodes?.length
  ? booking.ticketCodes
  : booking.ticketCode
    ? [{ code: booking.ticketCode, seatCode: null, ticketNumber: 1 }]
    : [];

/** The logged-in user's bookings, with Cancel on those that are still cancellable. */
export default function BookingsPage() {
  const toast = useToast();
  const [bookings, setBookings] = useState(null);
  const [error, setError] = useState('');
  const [target, setTarget] = useState(null);
  const [busy, setBusy] = useState(false);
  const [reviewing, setReviewing] = useState(null);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const qrCanvases = useRef(new Map());
  const [pdfBusy, setPdfBusy] = useState(null);

  const load = useCallback(async () => {
    try { setBookings(await api.myBookings()); } catch (e) { setError(e.message); setBookings([]); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const confirmCancel = async () => {
    setBusy(true);
    try { await api.cancelBooking(target.id); toast('Booking cancelled. Your tickets were released.'); setTarget(null); load(); }
    catch (e) { toast(e.message, 'error'); setTarget(null); load(); }
    finally { setBusy(false); }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    try {
      await api.addReview(reviewing.eventId, { rating, comment });
      toast('Review added');
      setReviewing(null);
    } catch (err) { toast(err.message, 'error'); }
  };

  const downloadTicket = async (booking) => {
    const ticketCodes = ticketCodesFor(booking);
    if (!ticketCodes.length) return;
    setPdfBusy(booking.id);
    try {
      const { jsPDF } = await import('jspdf');
      const pdf = new jsPDF({ unit: 'mm', format: 'a4' });
      ticketCodes.forEach((ticket, index) => {
        if (index > 0) pdf.addPage();
        pdf.setFillColor(238, 242, 255);
        pdf.roundedRect(15, 15, 180, 267, 8, 8, 'F');
        pdf.setTextColor(20, 30, 70);
        pdf.setFont('helvetica', 'bold');
        pdf.setFontSize(22);
        pdf.text('BOOKMYSEAT - EVENT TICKET', 105, 38, { align: 'center' });
        pdf.setFontSize(18);
        pdf.text(booking.event.name, 105, 58, { align: 'center' });
        pdf.setFontSize(11);
        pdf.setFont('helvetica', 'normal');
        pdf.text(`Ticket ${ticket.ticketNumber || index + 1} of ${ticketCodes.length}`, 105, 70, { align: 'center' });
        pdf.text(`${fmtDate(booking.event.dateTime)} at ${fmtTime(booking.event.dateTime)}`, 105, 78, { align: 'center' });
        pdf.text(`Venue: ${booking.event.venue}`, 105, 86, { align: 'center' });
        const mapUrl = booking.event.venueMapUrl;
        let detailY = 94;
        if (mapUrl) {
          pdf.setTextColor(37, 99, 235);
          pdf.text('Open venue in Google Maps', 105, detailY, { align: 'center' });
          pdf.link(55, detailY - 5, 100, 8, { url: mapUrl });
          pdf.setTextColor(20, 30, 70);
          detailY += 8;
        }
        pdf.text(`Booking #${booking.id}`, 105, detailY, { align: 'center' });
        pdf.text(`Seat: ${ticket.seatCode || booking.seatNumbers[index] || '-'}`, 105, detailY + 8, { align: 'center' });
        const canvas = qrCanvases.current.get(ticket.code);
        if (canvas) pdf.addImage(canvas.toDataURL('image/png'), 'PNG', 65, detailY + 18, 80, 80);
        pdf.setFont('helvetica', 'bold');
        pdf.setFontSize(10);
        pdf.text(ticket.code, 105, detailY + 108, { align: 'center' });
        pdf.setFont('helvetica', 'normal');
        pdf.setFontSize(9);
        pdf.text('Scan this QR code at the venue for ticket verification.', 105, detailY + 116, { align: 'center' });
      });
      pdf.save(`ticket-${booking.id}.pdf`);
    } catch (err) {
      toast(err.message || 'Unable to download the ticket PDF.', 'error');
    } finally {
      setPdfBusy(null);
    }
  };

  return (
    <main className="mx-auto max-w-4xl px-4 pb-16">
      <section className="reveal relative my-6 overflow-hidden rounded-[2rem] bg-gradient-to-br from-cobalt-600 to-ink-900 px-6 py-8 text-white shadow-xl sm:px-10">
        <div className="hero-grid absolute inset-0 opacity-40" />
        <div className="relative">
          <span className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-cobalt-100"><CalendarDays className="h-4 w-4" />Your itinerary</span>
          <h1 className="mt-3 text-4xl font-extrabold sm:text-5xl">My bookings</h1>
          <p className="mt-2 max-w-xl text-sm text-cobalt-100 sm:text-base">Your tickets, newest first. Cancel any booking until the event begins.</p>
        </div>
      </section>
      <ErrorNote message={error} />
      {bookings === null && <div className="h-32 animate-pulse rounded-2xl bg-white" />}
      <ul className="space-y-4">
        {bookings?.map((b) => {
          const s = styleFor(b.event.category);
          const cancelled = b.status === 'cancelled';
          const ticketCodes = ticketCodesFor(b);
          return (
            <li key={b.id} className={`event-card flex flex-col overflow-hidden rounded-2xl bg-white shadow-ticket sm:flex-row ${cancelled ? 'opacity-70' : ''}`}>
              <div className={`h-2 sm:h-auto sm:w-2 ${cancelled ? 'bg-ink-300' : s.band}`} />
              <div className="flex-1 p-5">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${s.badge}`}>{s.emoji} {s.label}</span>
                  <span className={`rounded-md px-2 py-0.5 text-xs font-semibold ${cancelled ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'}`}>{cancelled ? 'Cancelled' : 'Confirmed'}</span>
                  <span className="text-xs text-ink-500">Booking #{b.id}</span>
                </div>
                <h2 className={`mt-2 text-xl font-bold ${cancelled ? 'line-through decoration-ink-300' : ''}`}>{b.event.name}</h2>
                <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-500"><MapPin className="h-4 w-4" /><VenueLink venue={b.event.venue} mapUrl={b.event.venueMapUrl} /></p>
                <p className="text-sm text-ink-500">{fmtDate(b.event.dateTime)} at {fmtTime(b.event.dateTime)}</p>
                <p className="mt-2 text-xs text-ink-500">Booked on {fmtDate(b.bookedAt)}, {fmtTime(b.bookedAt)}</p>
                {b.seatNumbers?.length > 0 && (
                  <p className="mt-2 text-xs font-medium text-cobalt-700">Seats: {b.seatNumbers.join(', ')}</p>
                )}
                {b.status === 'confirmed' && ticketCodes.length > 0 && (
                  <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    {ticketCodes.map((ticket, index) => (
                      <div key={ticket.code} className="flex items-center gap-3 rounded-xl bg-paper p-3">
                        <QRCodeSVG value={ticket.code} size={72} />
                        <div>
                          <p className="text-xs text-ink-500">Ticket {ticket.ticketNumber || index + 1}</p>
                          <p className="font-mono text-xs font-bold">{ticket.code}</p>
                          {ticket.seatCode && <p className="text-xs text-ink-500">Seat {ticket.seatCode}</p>}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
              <div className="stub-divider hidden sm:block sm:border-l-2 sm:border-t-0" style={{ borderTop: 0, borderLeft: '2px dashed #D6D9EC' }} />
              <div className="flex items-center justify-between gap-4 bg-marigold-100/50 p-5 sm:w-52 sm:flex-col sm:items-end sm:justify-center">
                <div className="sm:text-right">
                  <p className="font-display text-2xl font-extrabold">{money(b.totalPrice)}</p>
                  <p className="text-xs text-ink-500">{b.tickets} ticket{b.tickets > 1 ? 's' : ''}</p>
                </div>
                {b.canCancel && <button className="btn-ghost !text-rose-700" onClick={() => setTarget(b)}>Cancel</button>}
                {b.status === 'confirmed' && ticketCodes.length > 0 &&
                  <button className="btn-ghost flex items-center gap-2" onClick={() => downloadTicket(b)} disabled={pdfBusy === b.id}>
                    <Download className="h-4 w-4" />{pdfBusy === b.id ? 'Preparing PDF…' : 'Download PDF'}
                  </button>}
                {b.status === 'confirmed' && new Date(b.event.dateTime) <= new Date() &&
                  <button className="btn-ghost" onClick={() => { setReviewing(b); setRating(5); setComment(''); }}>Rate event</button>}
              </div>
            </li>
          );
        })}
      </ul>
      <div className="fixed left-[-9999px] top-0" aria-hidden="true">
        {bookings?.flatMap((booking) => ticketCodesFor(booking).map((ticket) => (
          <QRCodeCanvas
            key={ticket.code}
            value={ticket.code}
            size={180}
            ref={(canvas) => {
              if (canvas) qrCanvases.current.set(ticket.code, canvas);
            }}
          />
        )))}
      </div>
      {bookings?.length === 0 && !error && (
        <div className="rounded-2xl border-2 border-dashed border-ink-300 py-16 text-center">
          <TicketX className="mx-auto h-10 w-10 text-ink-500" />
          <p className="mt-3 font-display text-xl font-bold">No bookings yet</p>
          <p className="text-sm text-ink-500">Find an event you like and your tickets will appear here.</p>
          <Link to="/" className="btn-primary mt-4">Browse events</Link>
        </div>
      )}
      {target && (
        <Modal title="Cancel this booking?" onClose={() => setTarget(null)}>
          <p className="text-sm text-ink-700">You are cancelling {target.tickets} ticket{target.tickets > 1 ? 's' : ''} for <strong>{target.event.name}</strong>. The seats go back on sale and this cannot be undone.</p>
          <div className="mt-6 flex gap-3">
            <button className="btn-ghost flex-1" onClick={() => setTarget(null)}>Keep booking</button>
            <button className="btn-danger flex-1" onClick={confirmCancel} disabled={busy}>{busy ? 'Cancelling…' : 'Cancel booking'}</button>
          </div>
        </Modal>
      )}
      {reviewing && (
        <Modal title={`Review ${reviewing.event.name}`} onClose={() => setReviewing(null)}>
          <form onSubmit={submitReview}>
            <label className="label" htmlFor="rating">Rating</label>
            <select id="rating" className="field" value={rating} onChange={(e) => setRating(Number(e.target.value))}>
              {[5,4,3,2,1].map((n) => <option key={n} value={n}>{n} star{n > 1 ? 's' : ''}</option>)}
            </select>
            <label className="label mt-4" htmlFor="review-comment">Comment</label>
            <textarea id="review-comment" className="field" rows="3" value={comment}
              onChange={(e) => setComment(e.target.value)} />
            <button className="btn-primary mt-5 w-full">Submit review</button>
          </form>
        </Modal>
      )}
    </main>
  );
}
