/**
 * Google Sign-In credential management.
 *
 * Stores the Google ID token in localStorage so it persists across
 * page reloads and tabs (same behaviour as MSAL's cache).
 * The token is ~1 hour lived; when it expires the user re-authenticates.
 */

const STORAGE_KEY = "google_id_token";

/** Decode a JWT payload without verification (for reading claims client-side). */
function decodePayload(token: string): Record<string, any> | null {
    try {
        const base64 = token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/");
        return JSON.parse(atob(base64));
    } catch {
        return null;
    }
}

/** Store a Google ID token. */
export function storeGoogleCredential(idToken: string): void {
    localStorage.setItem(STORAGE_KEY, idToken);
}

/** Retrieve the stored Google ID token, or null if missing / expired. */
export function getGoogleCredential(): string | null {
    const token = localStorage.getItem(STORAGE_KEY);
    if (!token) return null;

    const payload = decodePayload(token);
    if (payload && payload.exp * 1000 > Date.now()) {
        return token;
    }

    // Expired — clean up
    localStorage.removeItem(STORAGE_KEY);
    return null;
}

/** Clear the stored Google credential (used on logout). */
export function clearGoogleCredential(): void {
    localStorage.removeItem(STORAGE_KEY);
}

/** Get the Google user's email from the stored token, or null. */
export function getGoogleEmail(): string | null {
    const token = getGoogleCredential();
    if (!token) return null;
    const payload = decodePayload(token);
    return payload?.email ?? payload?.name ?? null;
}

/** Check whether the user is currently signed in via Google. */
export function isGoogleSignedIn(): boolean {
    return getGoogleCredential() !== null;
}
