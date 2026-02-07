import { useState, useEffect } from "react";
import { WeatherMoon24Regular, WeatherSunny24Regular } from "@fluentui/react-icons";
import { Button } from "@fluentui/react-components";

import styles from "./DarkModeButton.module.css";

interface Props {
    className?: string;
}

function getStoredTheme(): "light" | "dark" {
    return (localStorage.getItem("theme") as "light" | "dark") || "light";
}

function applyTheme(theme: "light" | "dark") {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("theme", theme);
}

export const DarkModeButton = ({ className }: Props) => {
    const [theme, setTheme] = useState<"light" | "dark">(getStoredTheme);

    useEffect(() => {
        applyTheme(theme);
    }, [theme]);

    const toggle = () => {
        setTheme(prev => (prev === "light" ? "dark" : "light"));
    };

    return (
        <div className={`${styles.container} ${className ?? ""}`}>
            <Button icon={theme === "dark" ? <WeatherSunny24Regular /> : <WeatherMoon24Regular />} onClick={toggle}>
                {theme === "dark" ? "Light mode" : "Dark mode"}
            </Button>
        </div>
    );
};
