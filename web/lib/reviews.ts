export type Person = { id: string; name: string; role: 'manager' | 'employee' }
export type Session = { user: Person; token: string }
export type ProviderName = 'ollama' | 'groq'
export type Providers = {
  ollama_online: boolean
  ollama_models: string[]
  default_provider: ProviderName
  default_ollama_model: string
  cloud_models: string[]
}

export const dimensions = [
  { key: 'output_quality', label: 'Output Quality', detail: 'Accuracy and care in delivered work.' },
  { key: 'attendance', label: 'Attendance', detail: 'Consistency and reliability.' },
  { key: 'teamwork', label: 'Teamwork', detail: 'Collaboration and support for others.' },
] as const

export type Scores = Record<(typeof dimensions)[number]['key'], number>
export type Draft = Scores & { comment: string }
export type Review = Draft & {
  id: string
  employee_id: string
  manager_id: string
  month: string
  created_at: string
}
export type Coaching = { focus: string; follow_up_question: string; suggested_comment: string }

const months = new Intl.DateTimeFormat('en', { month: 'long', year: 'numeric', timeZone: 'UTC' })
const dates = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeZone: 'UTC' })
export const currentMonth = () => new Date().toISOString().slice(0, 7)
export const monthLabel = (value: string) => months.format(new Date(`${value.slice(0, 7)}-01T00:00:00Z`))
export const dateLabel = (value: string) => dates.format(new Date(value))
