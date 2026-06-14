import { createContext, useContext, useState, ReactNode } from "react";
import { api, getToken, setToken } from "./api";

export type Role = "admin" | "site_lead" | "technician" | "viewer";

interface AuthState {
  token: string | null;
  email: string | null;
  role: Role | null;
  login: (email: string, role: Role) => Promise<void>;
  logout: () => void;
}

const Ctx = createContext<AuthState>(null!);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTok] = useState<string | null>(getToken());
  const [email, setEmail] = useState<string | null>(localStorage.getItem("solarscan_email"));
  const [role, setRole] = useState<Role | null>(
    localStorage.getItem("solarscan_role") as Role | null,
  );

  async function login(emailArg: string, roleArg: Role) {
    const res = await api.post<{ access_token: string }>("/auth/dev-login", {
      email: emailArg,
      role: roleArg,
    });
    setToken(res.access_token);
    setTok(res.access_token);
    setEmail(emailArg);
    setRole(roleArg);
    localStorage.setItem("solarscan_email", emailArg);
    localStorage.setItem("solarscan_role", roleArg);
  }

  function logout() {
    setToken(null);
    setTok(null);
    setEmail(null);
    setRole(null);
    localStorage.removeItem("solarscan_email");
    localStorage.removeItem("solarscan_role");
  }

  return (
    <Ctx.Provider value={{ token, email, role, login, logout }}>{children}</Ctx.Provider>
  );
}

export const useAuth = () => useContext(Ctx);
