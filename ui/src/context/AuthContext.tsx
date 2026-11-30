import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { http, json, readSession, setUnauthorizedHandler, writeSession } from "@/services/http";
import type { Session, User } from "@/types/api";

interface AuthValue {
  user: User | null;
  signIn: (username: string, password: string) => Promise<void>;
  signOut: () => void;
  can: (...roles: string[]) => boolean;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(() => readSession<Session>());

  const signOut = useCallback(() => {
    writeSession(null);
    setSession(null);
  }, []);

  useEffect(() => setUnauthorizedHandler(signOut), [signOut]);

  const signIn = useCallback(async (username: string, password: string) => {
    const s = await http<Session>("/api/v1/auth/login", json({ username, password }));
    writeSession(s);
    setSession(s);
  }, []);

  const value = useMemo<AuthValue>(() => ({
    user: session?.user ?? null,
    signIn,
    signOut,
    can: (...roles) => !!session && (session.user.roles.includes("ADMIN") || roles.some((r) => session.user.roles.includes(r))),
  }), [session, signIn, signOut]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const v = useContext(AuthContext);
  if (!v) throw new Error("useAuth outside AuthProvider");
  return v;
}
