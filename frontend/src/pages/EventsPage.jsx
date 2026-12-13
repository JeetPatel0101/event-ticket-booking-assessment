import { useCallback, useEffect, useState } from 'react';
import { CalendarSearch, Search, Sparkles, SlidersHorizontal, Ticket, X } from 'lucide-react';
import { api } from '../api';
import EventCard, { EventCardSkeleton } from '../components/EventCard';
import BookModal from '../components/BookModal';
import { ErrorNote } from '../components/Modal';
import { CATEGORIES, styleFor } from '../utils';

const EMPTY = { name: '', venue: '', category: '', dateFrom: '', dateTo: '', minPrice: '', maxPrice: '' };

/** Dashboard: upcoming events with live search and filters. */
export default function EventsPage() {
  const [filters, setFilters] = useState(EMPTY);
  const [events, setEvents] = useState(null);
  const [error, setError] = useState('');
  const [booking, setBooking] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  const [reviews, setReviews] = useState({});
  const set = (k) => (e) => setFilters({ ...filters, [k]: e.target.value });
  const active = Object.values(filters).some(Boolean);

  const load = useCallback(async (f) => {
    try {
      setError('');
      // Past events remain visible so their review averages can be displayed.
      setEvents(await api.searchEvents({ ...f, includePast: 'true' }));
    } catch (e) { setError(e.message); setEvents([]); }
  }, []);

  // Debounce so typing does not fire a request per keystroke.
  useEffect(() => {
    const t = setTimeout(() => load(filters), 250);
    return () => clearTimeout(t);
  }, [filters, load]);

  useEffect(() => {
    if (!events) return;
    Promise.all(events.map(async (ev) => [ev.id, await api.eventReviews(ev.id)]))
      .then((pairs) => setReviews(Object.fromEntries(pairs)))
      .catch(() => {});
  }, [events]);

  return (
    <main className="mx-auto max-w-6xl px-4 pb-16">
      <section className="reveal relative my-6 overflow-hidden rounded-[2rem] bg-ink-900 px-6 py-8 text-white shadow-2xl shadow-ink-900/15 sm:px-10 sm:py-10">
        <div className="hero-grid absolute inset-0 opacity-60" />
        <div className="hero-glow absolute -right-20 -top-24 h-80 w-80" />
        <div className="relative flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-semibold text-marigold-400"><Sparkles className="h-3.5 w-3.5" />Discover your next moment</span>
            <h1 className="mt-4 text-4xl font-extrabold leading-tight sm:text-6xl">Find something<br /><span className="text-marigold-400">unforgettable.</span></h1>
            <p className="mt-4 max-w-xl text-sm leading-6 text-ink-300 sm:text-base">Explore upcoming concerts, conferences, sports and theatre — all in one place.</p>
          </div>
          <div className="glass-panel float-slow grid w-full max-w-sm grid-cols-2 gap-px overflow-hidden rounded-2xl border border-white/10">
            <div className="p-4"><p className="text-3xl font-extrabold">{events?.length ?? '—'}</p><p className="text-xs text-ink-300">Events available</p></div>
            <div className="p-4"><Ticket className="mb-1 h-5 w-5 text-marigold-400" /><p className="text-xs text-ink-300">Instant booking</p></div>
          </div>
        </div>
      </section>

      <section aria-label="Search and filters" className="reveal-delay rounded-2xl border border-white/80 bg-white/90 p-4 shadow-ticket backdrop-blur">
        <div className="flex gap-3">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-ink-500" />
            <input aria-label="Search by event name" className="field pl-10" placeholder="Search by event name" value={filters.name} onChange={set('name')} />
          </div>
          <button className="btn-ghost lg:hidden" onClick={() => setShowFilters(!showFilters)} aria-expanded={showFilters}><SlidersHorizontal className="h-4 w-4" />Filters</button>
        </div>
        <div className={`${showFilters ? 'grid' : 'hidden'} mt-4 gap-3 sm:grid-cols-2 lg:grid lg:grid-cols-5`}>
          <input aria-label="Venue" className="field" placeholder="Venue" value={filters.venue} onChange={set('venue')} />
          <input aria-label="From date" type="date" className="field" value={filters.dateFrom} onChange={set('dateFrom')} title="From date" />
          <input aria-label="To date" type="date" className="field" value={filters.dateTo} onChange={set('dateTo')} title="To date" />
          <input aria-label="Minimum price" type="number" min="0" className="field" placeholder="Min price" value={filters.minPrice} onChange={set('minPrice')} />
          <input aria-label="Maximum price" type="number" min="0" className="field" placeholder="Max price" value={filters.maxPrice} onChange={set('maxPrice')} />
        </div>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {['', ...CATEGORIES].map((c) => {
            const on = filters.category === c;
            return (
              <button key={c || 'all'} onClick={() => setFilters({ ...filters, category: c })} aria-pressed={on}
                className={`rounded-full px-3.5 py-1.5 text-sm font-medium transition ${on ? 'bg-ink-900 text-white' : 'bg-paper text-ink-700 hover:bg-cobalt-50'}`}>
                {c ? `${styleFor(c).emoji} ${styleFor(c).label}` : 'All'}
              </button>
            );
          })}
          {active && <button className="ml-auto inline-flex items-center gap-1 text-sm font-medium text-cobalt-600 hover:underline" onClick={() => setFilters(EMPTY)}><X className="h-4 w-4" />Clear filters</button>}
        </div>
      </section>

      <div className="mt-6"><ErrorNote message={error} /></div>
      <section className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-3" aria-busy={events === null}>
        {events === null && Array.from({ length: 6 }, (_, i) => <EventCardSkeleton key={i} />)}
        {events?.map((ev) => <EventCard key={ev.id} event={ev} review={reviews[ev.id]} onBook={setBooking} />)}
      </section>
      {events?.length === 0 && !error && (
        <div className="mt-6 rounded-2xl border-2 border-dashed border-ink-300 py-16 text-center">
          <CalendarSearch className="mx-auto h-10 w-10 text-ink-500" />
          <p className="mt-3 font-display text-xl font-bold">No events match</p>
          <p className="text-sm text-ink-500">{active ? 'Try widening your dates or price range.' : 'New events will show up here when they are added.'}</p>
          {active && <button className="btn-ghost mt-4" onClick={() => setFilters(EMPTY)}>Clear filters</button>}
        </div>
      )}
      {booking && <BookModal event={booking} onClose={() => setBooking(null)} onBooked={() => { setBooking(null); load(filters); }} />}
    </main>
  );
}
