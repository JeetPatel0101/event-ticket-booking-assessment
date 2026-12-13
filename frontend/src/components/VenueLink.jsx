export default function VenueLink({ venue, mapUrl, className = '' }) {
  if (!mapUrl) return <span className={className}>{venue}</span>;
  return (
    <a
      className={`underline-offset-2 hover:underline ${className}`}
      href={mapUrl}
      target="_blank"
      rel="noopener noreferrer"
      title={`Open ${venue} in Google Maps`}
    >
      {venue}
    </a>
  );
}
