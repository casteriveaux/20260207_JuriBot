import { DefaultButton } from "@fluentui/react";
import { useMsal } from "@azure/msal-react";
import { useTranslation } from "react-i18next";
import { useState, useEffect, useContext } from "react";

import styles from "./LogoutButton.module.css";
import { appServicesLogout, getUsername } from "../../authConfig";
import { isGoogleSignedIn, clearGoogleCredential } from "../../googleAuth";
import { LoginContext } from "../../loginContext";

export const LogoutButton = () => {
    const { instance } = useMsal();
    const activeAccount = instance.getActiveAccount();
    const [username, setUsername] = useState("");
    const { t } = useTranslation();
    const { setLoggedIn } = useContext(LoginContext);

    useEffect(() => {
        const fetchUsername = async () => {
            setUsername((await getUsername(instance)) ?? "");
        };
        fetchUsername();
    }, [instance]);

    const handleLogout = () => {
        if (isGoogleSignedIn()) {
            // Google sign-in: just clear the local credential and redirect to login
            clearGoogleCredential();
            setLoggedIn(false);
            window.location.href = `${window.location.origin}/login`;
            return;
        }

        if (activeAccount) {
            // MSAL (Microsoft) sign-in: use MSAL logout popup
            const redirectToLogin = `${window.location.origin}/login`;
            instance
                .logoutPopup({
                    mainWindowRedirectUri: redirectToLogin,
                    account: instance.getActiveAccount()
                })
                .catch(error => console.error(error));
        } else {
            appServicesLogout();
        }
    };

    return (
        <DefaultButton
            text={username ? `${t("logout")}\n${username}` : t("logout")}
            className={styles.logoutButton}
            onClick={handleLogout}
        />
    );
};
