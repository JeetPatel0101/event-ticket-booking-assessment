import { useEffect } from 'react';
import { Html5QrcodeScanner } from 'html5-qrcode';

export default function TicketScanner({ onScan }) {
  useEffect(() => {
    const scanner = new Html5QrcodeScanner(
      'ticket-reader',
      { fps: 10, qrbox: { width: 240, height: 240 }, rememberLastUsedCamera: true },
      false,
    );
    scanner.render((code) => {
      scanner.clear().catch(console.error);
      onScan(code);
    }, () => {});
    return () => {
      scanner.clear().catch(console.error);
    };
  }, [onScan]);
  return <div id="ticket-reader" className="mt-4" />;
}
