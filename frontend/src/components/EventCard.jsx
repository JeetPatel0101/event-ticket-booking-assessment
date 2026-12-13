import { CalendarDays, Clock, MapPin } from 'lucide-react';
import VenueLink from './VenueLink';
import { fmtDay, fmtTime, hasStarted, money, styleFor } from '../utils';

/** An event rendered as a ticket: details on the left, price stub below a perforated divider. */
export default function EventCard({ event, onBook, review }) {
  const s = styleFor(event.category);
  const started = hasStarted(event.dateTime);
  const soldOut = event.seatsAvailable === 0;
  const low = !soldOut && event.seatsAvailable <= 10;
  const disabled = started || soldOut;
  const { month, day } = fmtDay(event.dateTime);

  return (
    <article className="event-card flex flex-col overflow-hidden rounded-2xl bg-white shadow-ticket">
      <div className={`h-1.5 ${s.band}`} />
      <div className="flex gap-4 p-5">
        <div className="flex h-16 w-14 shrink-0 flex-col items-center justify-center rounded-xl bg-gradient-to-br from-paper to-cobalt-50 font-display ring-1 ring-inset ring-ink-300/30">
          <span className="text-xs font-semibold text-ink-500">{month}</span>
          <span className="text-2xl font-extrabold leading-none">{day}</span>
        </div>
        <div className="min-w-0 flex-1">
          <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold ${s.badge}`}>{s.emoji} {s.label}</span>
          <h3 className="mt-1.5 text-lg font-bold leading-snug">{event.name}</h3>
          <p className="mt-1 flex items-center gap-1.5 text-sm text-ink-500"><MapPin className="h-4 w-4 shrink-0" /><VenueLink venue={event.venue} mapUrl={event.venueMapUrl} className="truncate" /></p>
          <p className="mt-0.5 flex items-center gap-1.5 text-sm text-ink-500"><Clock className="h-4 w-4 shrink-0" />{fmtTime(event.dateTime)}<CalendarDays className="ml-2 h-4 w-4 shrink-0" /><span className="truncate">{event.code}</span></p>
          {review?.count > 0 && <p className="mt-1 text-xs font-semibold text-marigold-600">★ {review.average} ({review.count} review{review.count > 1 ? 's' : ''})</p>}
        </div>
      </div>
      <div className="stub-divider mx-0" />
      <div className="flex items-center justify-between gap-3 bg-gradient-to-r from-marigold-100/70 to-cobalt-50/70 px-5 py-4">
        <div>
          <p className="font-display text-2xl font-extrabold">{money(event.price)}</p>
          <p className={`text-xs font-medium ${soldOut ? 'text-rose-600' : low ? 'text-orange-600' : 'text-ink-500'}`}>
            {started ? 'Event has started' : soldOut ? 'Sold out' : low ? `Only ${event.seatsAvailable} left` : `${event.seatsAvailable} seats left`}
          </p>
        </div>
        <button className="btn-primary" disabled={disabled} onClick={() => onBook(event)}
          aria-label={disabled ? `${event.name}: ${started ? 'started' : 'sold out'}` : `Book tickets for ${event.name}`}>
          {started ? 'Started' : soldOut ? 'Sold out' : 'Book'}
        </button>
      </div>
    </article>
  );
}

export function EventCardSkeleton() {
  return (
    <div className="animate-pulse overflow-hidden rounded-2xl bg-white shadow-ticket" aria-hidden="true">
      <div className="h-2 bg-ink-300/40" />
      <div className="flex gap-4 p-5"><div className="h-16 w-14 rounded-xl bg-paper" /><div className="flex-1 space-y-2.5"><div className="h-4 w-20 rounded bg-paper" /><div className="h-5 w-3/4 rounded bg-paper" /><div className="h-4 w-1/2 rounded bg-paper" /></div></div>
      <div className="h-[74px] bg-marigold-100/40" />
    </div>
  );
}
