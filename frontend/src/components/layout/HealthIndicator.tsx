import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useHealth } from '@/hooks/useHealth'
import { errorMessage } from '@/lib/api'
import { cn } from '@/lib/utils'

function Row({ label, ok, value }: { label: string; ok: boolean; value: string }) {
  return (
    <div className="flex items-center justify-between gap-4 px-2 py-1 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className={cn('font-medium', ok ? 'text-emerald-600 dark:text-emerald-400' : 'text-destructive')}>
        {value}
      </span>
    </div>
  )
}

/** Green/red dot for Ollama status; click for details. */
export function HealthIndicator() {
  const { data, error, isPending } = useHealth()
  const state = isPending ? 'checking' : data?.ok ? 'ok' : 'down'
  const label = { checking: 'Checking Ollama…', ok: 'Ollama ready', down: 'Ollama problem' }[state]
  const detail = error ? errorMessage(error) : data?.detail

  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" size="sm" aria-label={`${label}. Show details`} className="gap-2">
          <span
            aria-hidden
            className={cn(
              'size-2.5 rounded-full',
              state === 'ok' && 'bg-emerald-500',
              state === 'down' && 'bg-red-500',
              state === 'checking' && 'animate-pulse bg-muted-foreground',
            )}
          />
          <span className="hidden text-xs sm:inline">{label}</span>
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-72">
        <DropdownMenuLabel>Local model status</DropdownMenuLabel>
        <DropdownMenuSeparator />
        {data && (
          <>
            <Row label="Ollama" ok={data.ollama_reachable} value={data.ollama_reachable ? 'reachable' : 'offline'} />
            <Row label={data.embed_model} ok={data.embed_model_installed} value={data.embed_model_installed ? 'installed' : 'missing'} />
            <Row label={data.chat_model} ok={data.chat_model_installed} value={data.chat_model_installed ? 'installed' : 'missing'} />
            <DropdownMenuSeparator />
          </>
        )}
        {detail && <p className="px-2 py-1 text-xs text-muted-foreground">{detail}</p>}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
