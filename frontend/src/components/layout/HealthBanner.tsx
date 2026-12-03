import { AlertTriangle } from 'lucide-react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { useHealth } from '@/hooks/useHealth'
import { errorMessage } from '@/lib/api'

/** Shown only when the backend or Ollama needs attention. */
export function HealthBanner() {
  const { data, error } = useHealth()
  if (!error && (!data || data.ok)) return null

  return (
    <Alert variant="destructive" className="mx-auto mb-4 max-w-4xl">
      <AlertTriangle aria-hidden />
      <AlertTitle>{error ? 'Backend unreachable' : 'Ollama needs attention'}</AlertTitle>
      <AlertDescription>{error ? errorMessage(error) : data?.detail}</AlertDescription>
    </Alert>
  )
}
