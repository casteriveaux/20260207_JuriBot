import { useEffect, useRef, useState } from "react";
import { useMsal } from "@azure/msal-react";
import { Outlet } from "react-router-dom";
import { useLogin, checkLoggedIn } from "./authConfig";
import { LoginContext } from "./loginContext";

const LayoutWrapper = () => {
    const [loggedIn, setLoggedIn] = useState(false);
    if (useLogin) {
        const { instance } = useMsal();
        const mounted = useRef<boolean>(true);
        useEffect(() => {
            mounted.current = true;
            checkLoggedIn(instance)
                .then(isLoggedIn => {
                    if (mounted.current) setLoggedIn(isLoggedIn);
                })
                .catch(e => {
                    console.error("checkLoggedIn failed", e);
                });
            return () => {
                mounted.current = false;
            };
        }, [instance]);

        return (
            <LoginContext.Provider value={{ loggedIn, setLoggedIn }}>
                <Outlet />
            </LoginContext.Provider>
        );
    } else {
        return (
            <LoginContext.Provider value={{ loggedIn, setLoggedIn }}>
                <Outlet />
            </LoginContext.Provider>
        );
    }
};

export default LayoutWrapper;
