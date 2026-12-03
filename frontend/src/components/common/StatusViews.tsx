import { Link, useRouter, type ErrorComponentProps } from '@tanstack/react-router'
import { FileQuestion, TriangleAlert } from 'lucide-react'
import type { ReactNode } from 'react'

import { Button } from '@/components/ui/button'
import { errorMessage } from '@/lib/api'

function CenteredMessage({
  icon,
  title,
  children,
  actions,
}: {
  icon: ReactNode
  title: string
  children: ReactNode
  actions: ReactNode
}) {
  return (
    <div className="flex min-h-0 flex-1 items-center justify-center p-6">
      <div className="max-w-md space-y-4 text-center" role="alert">
        <div className="mx-auto flex size-12 items-center justify-center rounded-full bg-muted">
          {icon}
        </div>
        <h2 className="text-xl font-semibold">{title}</h2>
        <div className="text-sm text-muted-foreground">{children}</div>
        <div className="flex flex-wrap justify-center gap-2">{actions}</div>
      </div>
    </div>
  )
}

export function NotFoundView() {
  return (
    <CenteredMessage
      icon={<FileQuestion className="size-6" aria-hidden />}
      title="Page not found"
      actions={
        <Button asChild>
          <Link to="/chat">Go to chat</Link>
        </Button>
      }
    >
      The page you are looking for does not exist.
    </CenteredMessage>
  )
}

export function RouteErrorView({ error, reset }: ErrorComponentProps) {
  const router = useRouter()
  return (
    <CenteredMessage
      icon={<TriangleAlert className="size-6 text-destructive" aria-hidden />}
      title="Something went wrong"
      actions={
        <>
          <Button
            onClick={() => {
              reset()
              void router.invalidate()
            }}
          >
            Try again
          </Button>
          <Button variant="outline" asChild>
            <Link to="/chat">Go to chat</Link>
          </Button>
        </>
      }
    >
      <p className="break-words">{errorMessage(error)}</p>
    </CenteredMessage>
  )
}
