import { Link, useRouterState } from '@tanstack/react-router'
import { BookOpen, FileText, FileType2, Library, MessageSquare, NotebookText } from 'lucide-react'

import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar,
} from '@/components/ui/sidebar'

type NavTo = '/chat' | '/upload/pdf' | '/upload/docx' | '/upload/text' | '/library'

interface NavItem {
  to: NavTo
  label: string
  icon: typeof MessageSquare
}

const MAIN: NavItem[] = [
  { to: '/chat', label: 'Chat', icon: MessageSquare },
  { to: '/library', label: 'Library', icon: Library },
]

const UPLOADS: NavItem[] = [
  { to: '/upload/pdf', label: 'Upload PDF', icon: FileText },
  { to: '/upload/docx', label: 'Upload Word', icon: FileType2 },
  { to: '/upload/text', label: 'Upload Text / Markdown', icon: NotebookText },
]

function NavGroup({ label, items }: { label: string; items: NavItem[] }) {
  const pathname = useRouterState({ select: (state) => state.location.pathname })
  const { isMobile, setOpenMobile } = useSidebar()

  return (
    <SidebarGroup>
      <SidebarGroupLabel>{label}</SidebarGroupLabel>
      <SidebarGroupContent>
        <SidebarMenu>
          {items.map(({ to, label: itemLabel, icon: Icon }) => {
            const active = pathname === to || pathname.startsWith(`${to}/`)
            return (
              <SidebarMenuItem key={to}>
                <SidebarMenuButton asChild isActive={active} tooltip={itemLabel}>
                  <Link
                    to={to}
                    aria-current={active ? 'page' : undefined}
                    onClick={() => isMobile && setOpenMobile(false)}
                  >
                    <Icon aria-hidden />
                    <span>{itemLabel}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            )
          })}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  )
}

export function AppSidebar() {
  const { isMobile, setOpenMobile } = useSidebar()
  return (
    <Sidebar collapsible="icon">
      <nav aria-label="Main" className="flex h-full min-h-0 flex-col">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" asChild>
              <Link
                to="/chat"
                onClick={() => isMobile && setOpenMobile(false)}
              >
                <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                  <BookOpen className="size-4" aria-hidden />
                </div>
                <div className="grid flex-1 text-left leading-tight">
                  <span className="truncate font-semibold">RAG Chat</span>
                  <span className="truncate text-xs text-muted-foreground">Local & private</span>
                </div>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <NavGroup label="Workspace" items={MAIN} />
        <NavGroup label="Add documents" items={UPLOADS} />
      </SidebarContent>
      <SidebarFooter>
        <p className="px-2 text-xs text-muted-foreground group-data-[collapsible=icon]:hidden">
          Runs fully on this machine via Ollama.
        </p>
      </SidebarFooter>
      </nav>
      <SidebarRail />
    </Sidebar>
  )
}
