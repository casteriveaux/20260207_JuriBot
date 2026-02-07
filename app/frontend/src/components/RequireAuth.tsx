import { Navigate, useLocation } from "react-router-dom";
import { useContext } from "react";
import { useLogin } from "../authConfig";
import { LoginContext } from "../loginContext";

/**
 * When login is enabled, redirects to /login if the user is not authenticated.
 * Otherwise renders children.
 */
export const RequireAuth = ({ children }: { children: React.ReactNode }) => {
    const { loggedIn } = useContext(LoginContext);
    const location = useLocation();

    if (!useLogin) {
        return <>{children}</>;
    }

    if (!loggedIn) {
        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    return <>{children}</>;
};
