export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message)
  }
}

// Backend error codes -> Polish messages shown to the user.
const ERROR_MESSAGES: Record<string, string> = {
  INVALID_CREDENTIALS: "Nieprawidłowy e-mail lub hasło.",
  UNAUTHORIZED: "Sesja wygasła. Zaloguj się ponownie.",
  ACCOUNT_INACTIVE: "To konto zostało dezaktywowane.",
  FORBIDDEN: "Nie masz uprawnień do tej operacji.",
  NOT_FOUND: "Nie znaleziono.",
  EMAIL_TAKEN: "Konto z tym adresem e-mail już istnieje.",
  DISPLAY_NAME_TAKEN: "Ta nazwa użytkownika jest już zajęta.",
  REVIEW_EXISTS: "Masz już opinię o tym lokalu.",
  VALIDATION_ERROR: "Sprawdź poprawność wprowadzonych danych.",
  REPORT_ALREADY_RESOLVED: "To zgłoszenie zostało już rozpatrzone.",
  OWNER_EXISTS: "Ten użytkownik jest już właścicielem tego lokalu.",
  REPORT_EXISTS: "Ta opinia została już przez Ciebie zgłoszona.",
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token =
    typeof window !== "undefined" ? localStorage.getItem("token") : null
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init.headers,
    },
  })
  const inactive =
    res.status === 403 &&
    (await res
      .clone()
      .json()
      .then((b) => b?.error?.code === "ACCOUNT_INACTIVE")
      .catch(() => false))
  if ((res.status === 401 || inactive) && token) {
    // Token expired, invalid or its account deactivated: log out and retry
    // the request without it.
    localStorage.removeItem("token")
    localStorage.removeItem("user")
    window.dispatchEvent(new Event("auth-change"))
    return api<T>(path, init)
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    const code: string | undefined = body?.error?.code
    let message =
      (code && ERROR_MESSAGES[code]) ?? "Coś poszło nie tak. Spróbuj ponownie."
    // Validation errors carry per-field explanations (from the backend, in English).
    const details: { message: string }[] = body?.error?.details ?? []
    if (code === "VALIDATION_ERROR" && details.length > 0) {
      message += " " + details.map((d) => d.message).join(" ")
    }
    throw new ApiError(res.status, message)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export type Paginated<T> = {
  items: T[]
  page: number
  page_size: number
  total: number
}

export type City = {
  id: number
  name: string
  voivodeship: string
  count: number
}

export type RankingItem = {
  rank: number
  venue: { id: number; name: string; address: string }
  kebab_index: number
  review_count: number
  has_enough_reviews: boolean
}

export type Scores = {
  sauce: number
  meat: number
  portion: number
  cleanliness: number
  survival: number
}

export type Venue = {
  id: number
  name: string
  address: string
  city: { id: number; name: string }
  kebab_index: number | null
  review_count: number
  has_enough_reviews: boolean
  category_averages: Partial<Record<keyof Scores, number | null>>
  is_open_now: boolean
  opening_hours: {
    day_of_week: number
    open_time: string
    close_time: string
  }[]
  menu: { id: number; name: string; price: string }[]
  can_edit: boolean
}

// Index = day_of_week from the backend (0 = Sunday).
export const DAYS = ["Nd", "Pn", "Wt", "Śr", "Cz", "Pt", "Sb"]
export const DAY_NAMES = [
  "Niedziela",
  "Poniedziałek",
  "Wtorek",
  "Środa",
  "Czwartek",
  "Piątek",
  "Sobota",
]

export type Badge = { id: number; name: string; description: string }

export type Review = {
  id: number
  author: { id: number; display_name: string }
  comment: string | null
  scores: Scores
  average: number
  created_at: string
}

export const CATEGORIES: { key: keyof Scores; label: string }[] = [
  { key: "sauce", label: "Sos" },
  { key: "meat", label: "Mięso" },
  { key: "portion", label: "Porcja" },
  { key: "cleanliness", label: "Czystość" },
  { key: "survival", label: "Przeżywalność" },
]

// Polish plural form: plural(1, "lokal", "lokale", "lokali") -> "1 lokal"
export function plural(n: number, one: string, few: string, many: string) {
  const mod10 = n % 10
  const mod100 = n % 100
  const word =
    n === 1
      ? one
      : mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)
        ? few
        : many
  return `${n} ${word}`
}
