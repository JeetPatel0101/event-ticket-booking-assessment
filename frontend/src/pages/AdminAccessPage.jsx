import { Navigate, useParams } from 'react-router-dom';
import { useAuth } from '../auth';
import AuthPage from './AuthPage';

export default function AdminAccessPage() {
  const { secret } = useParams();
  const { user, isAdmin } = useAuth();

  if (user && isAdmin) return <Navigate to="/admin" replace />;
  return <AuthPage mode="admin" adminSecret={secret} />;
}
