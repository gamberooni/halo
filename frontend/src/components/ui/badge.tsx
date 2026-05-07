import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { Slot } from "radix-ui"

import { cn } from "@/lib/utils"

const badgeVariants = cva(
  "group/badge inline-flex h-5 w-fit shrink-0 items-center justify-center gap-1 overflow-hidden rounded-4xl border border-transparent px-2 py-0.5 text-xs font-medium whitespace-nowrap transition-all focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 has-data-[icon=inline-end]:pr-1.5 has-data-[icon=inline-start]:pl-1.5 aria-invalid:border-destructive aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 [&>svg]:pointer-events-none [&>svg]:size-3!",
  {
    variants: {
      variant: {
        // ── Base variants ────────────────────────────────────────────────
        default:
          "bg-primary text-primary-foreground [a]:hover:bg-primary/80",
        secondary:
          "bg-secondary text-secondary-foreground [a]:hover:bg-secondary/80",
        outline:
          "border-border text-foreground [a]:hover:bg-muted [a]:hover:text-muted-foreground",
        ghost:
          "hover:bg-muted hover:text-muted-foreground dark:hover:bg-muted/50",
        link:
          "text-primary underline-offset-4 hover:underline",

        // ── Status variants ──────────────────────────────────────────────
        destructive:
          "bg-red-50 text-red-700 border-red-200",
        success:
          "bg-emerald-50 text-emerald-700 border-emerald-200",
        warning:
          "bg-amber-50 text-amber-700 border-amber-200",

        // ── Role variants ────────────────────────────────────────────────
        "role-admin":
          "bg-slate-100 text-slate-700 border-slate-200",
        "role-outlet":
          "bg-teal-50 text-teal-700 border-teal-200",
        "role-staff":
          "bg-violet-50 text-violet-700 border-violet-200",

        // ── Linked-employee badge ────────────────────────────────────────
        linked:
          "bg-sky-50 text-sky-700 border-sky-200",

        // ── Conversation / appointment status ────────────────────────────
        "status-active":
          "bg-emerald-50 text-emerald-700 border-emerald-200",
        "status-pending":
          "bg-amber-50 text-amber-700 border-amber-200",
        "status-in-progress":
          "bg-sky-50 text-sky-700 border-sky-200",
        "status-resolved":
          "bg-slate-50 text-slate-500 border-slate-200",
        "status-cancelled":
          "bg-red-50 text-red-600 border-red-200",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

function Badge({
  className,
  variant = "default",
  asChild = false,
  ...props
}: React.ComponentProps<"span"> &
  VariantProps<typeof badgeVariants> & { asChild?: boolean }) {
  const Comp = asChild ? Slot.Root : "span"

  return (
    <Comp
      data-slot="badge"
      data-variant={variant}
      className={cn(badgeVariants({ variant }), className)}
      {...props}
    />
  )
}

export { Badge, badgeVariants }
