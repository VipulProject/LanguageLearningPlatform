import { Navigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { Loading } from "./ui";

export function RequireAuth({ role, children }) {
  const { user, ready } = useAuth();
  if (!ready) return <Loading label="Opening your studio" />;
  if (!user) return <Navigate to="/login" replace />;
  if (role && !(user.roles || []).includes(role)) return <Navigate to="/" replace />;
  return children;
}
