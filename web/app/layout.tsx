import type { ReactNode } from 'react'
import './globals.css'

export const metadata = {
  title: 'Crystal People | Monthly check-ins',
  description: 'A clear, consistent place for monthly performance conversations.',
}

export default function RootLayout({ children }: { children: ReactNode }) {
  return <html lang="en"><body>{children}</body></html>
}
