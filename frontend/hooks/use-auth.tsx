"use client"

import * as React from "react"

export type AuthUser = { id: number; display_name: string; role: string }

type AuthContext = {
  user: AuthUser | null
  login: (token: string, user: AuthUser) => void
  logout: () => void
}

const Ctx = React.createContext<AuthContext | null>(null)

// "auth-change" is fired here on login/logout and by lib/api.ts on an expired token.
const subscribe = (cb: () => void) => {
  window.addEventListener("auth-change", cb)
  return () => window.removeEventListener("auth-change", cb)
}
const notify = () => window.dispatchEvent(new Event("auth-change"))

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const saved = React.useSyncExternalStore(
    subscribe,
    () => localStorage.getItem("user"),
    () => null
  )
  const user = React.useMemo<AuthUser | null>(
    () => (saved ? JSON.parse(saved) : null),
    [saved]
  )

  const login = (token: string, u: AuthUser) => {
    localStorage.setItem("token", token)
    localStorage.setItem("user", JSON.stringify(u))
    notify()
  }

  const logout = () => {
    localStorage.removeItem("token")
    localStorage.removeItem("user")
    notify()
  }

  return <Ctx.Provider value={{ user, login, logout }}>{children}</Ctx.Provider>
}

export function useAuth() {
  const ctx = React.useContext(Ctx)
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider")
  return ctx
}
