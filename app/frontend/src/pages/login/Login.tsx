import { useEffect, useRef, useContext, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useMsal } from "@azure/msal-react";

import { useLogin, getRedirectUri, loginRequest, checkLoggedIn, googleClientId } from "../../authConfig";
import { LoginContext } from "../../loginContext";
import { storeGoogleCredential } from "../../googleAuth";

import appLogo from "../../assets/applogo.svg";
import styles from "./Login.module.css";

const Login = () => {
    const { t } = useTranslation();
    const navigate = useNavigate();
    const { loggedIn, setLoggedIn } = useContext(LoginContext);
    const { instance } = useMsal();
    const googleButtonRef = useRef<HTMLDivElement>(null);

    // Navigate away if already logged in
    useEffect(() => {
        if (loggedIn) {
            navigate("/", { replace: true });
        }
    }, [loggedIn, navigate]);

    // Handle successful Google credential response
    const handleGoogleCredential = useCallback(
        async (response: { credential: string }) => {
            storeGoogleCredential(response.credential);
            const isLoggedIn = await checkLoggedIn(instance);
            setLoggedIn(isLoggedIn);
            if (isLoggedIn) {
                navigate("/", { replace: true });
            }
        },
        [instance, setLoggedIn, navigate]
    );

    // Initialize Google Identity Services and render the Sign-In button
    useEffect(() => {
        if (!googleClientId) return;

        const initGoogle = () => {
            const google = window.google;
            if (!google?.accounts?.id) return false;

            google.accounts.id.initialize({
                client_id: googleClientId!,
                callback: handleGoogleCredential
            });

            if (googleButtonRef.current) {
                // Clear any previous button render
                googleButtonRef.current.innerHTML = "";
                google.accounts.id.renderButton(googleButtonRef.current, {
                    type: "standard",
                    theme: "outline",
                    size: "large",
                    text: "signin_with",
                    shape: "rectangular",
                    width: 250
                });
            }
            return true;
        };

        // The GIS script loads async; retry until it's available
        if (!initGoogle()) {
            const interval = setInterval(() => {
                if (initGoogle()) clearInterval(interval);
            }, 200);
            return () => clearInterval(interval);
        }
    }, [googleClientId, handleGoogleCredential]);

    // Handle Microsoft login via MSAL popup
    const handleMicrosoftLogin = () => {
        instance
            .loginPopup({
                ...loginRequest,
                redirectUri: getRedirectUri(),
                prompt: "select_account"
            })
            .then(async result => {
                if (result?.account) {
                    instance.setActiveAccount(result.account);
                }
                const isLoggedIn = await checkLoggedIn(instance);
                setLoggedIn(isLoggedIn);
                if (isLoggedIn) {
                    navigate("/", { replace: true });
                }
            })
            .catch(error => {
                console.error("Login failed:", error);
            });
    };

    if (!useLogin) {
        navigate("/", { replace: true });
        return null;
    }

    return (
        <div className={styles.page}>
            <div className={styles.card}>
                <img src={appLogo} alt="" className={styles.logo} aria-hidden />
                <h1 className={styles.title}>{t("headerTitle")}</h1>
                <p className={styles.subtitle}>{t("loginSubtitle", "Sign in to continue.")}</p>
                <div className={styles.actions}>
                    <button className={styles.microsoftButton} onClick={handleMicrosoftLogin} type="button">
                        <svg className={styles.microsoftLogo} viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
                            <rect x="1" y="1" width="9" height="9" fill="#f25022" />
                            <rect x="1" y="11" width="9" height="9" fill="#00a4ef" />
                            <rect x="11" y="1" width="9" height="9" fill="#7fba00" />
                            <rect x="11" y="11" width="9" height="9" fill="#ffb900" />
                        </svg>
                        <span>{t("loginMicrosoft", "Sign in with Microsoft")}</span>
                    </button>
                    {googleClientId && (
                        <div ref={googleButtonRef} className={styles.googleButtonContainer} />
                    )}
                </div>
            </div>
        </div>
    );
};

export default Login;
