import type { NextConfig } from 'next'
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { parseEnv } from 'node:util'

const envFile = resolve(process.cwd(), '../.env')
if (!process.env.NEXT_PUBLIC_API_BASE_URL && existsSync(envFile)) {
  const { NEXT_PUBLIC_API_BASE_URL } = parseEnv(readFileSync(envFile, 'utf8'))
  if (NEXT_PUBLIC_API_BASE_URL) process.env.NEXT_PUBLIC_API_BASE_URL = NEXT_PUBLIC_API_BASE_URL
}

const nextConfig: NextConfig = {
  poweredByHeader: false,
  turbopack: { root: process.cwd() },
}
export default nextConfig
