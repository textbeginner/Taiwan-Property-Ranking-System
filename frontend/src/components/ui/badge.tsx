import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"

import { cn } from "@/lib/utils"

const badgeVariants = cva(
  "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2",
  {
    variants: {
      variant: {
        default:
          "border-transparent bg-primary text-primary-foreground hover:bg-primary/80",
        secondary:
          "border-transparent bg-secondary text-secondary-foreground hover:bg-secondary/80",
        destructive:
          "border-transparent bg-destructive text-destructive-foreground hover:bg-destructive/80",
        outline: "text-foreground",
        success:
          "border-transparent bg-success/10 text-success",
        warning:
          "border-transparent bg-warning/10 text-warning",
        info:
          "border-transparent bg-info/10 text-info",
        // Urgency tier badges
        urgencyFresh:
          "border-transparent bg-success/10 text-success",
        urgencyNormal:
          "border-transparent bg-primary/10 text-primary",
        urgencyAging:
          "border-transparent bg-warning/10 text-warning",
        urgencyStale:
          "border-transparent bg-orange-500/10 text-orange-500",
        urgencyVeryStale:
          "border-transparent bg-destructive/10 text-destructive",
        // Quality grade badges
        qualityA:
          "border-transparent bg-success text-white",
        qualityB:
          "border-transparent bg-primary text-white",
        qualityC:
          "border-transparent bg-warning text-white",
        qualityD:
          "border-transparent bg-orange-500 text-white",
        qualityF:
          "border-transparent bg-destructive text-white",
        // Pipeline stages
        pipelineTracking:
          "border-transparent bg-info/10 text-info",
        pipelineContacted:
          "border-transparent bg-purple-500/10 text-purple-500",
        pipelineNegotiating:
          "border-transparent bg-warning/10 text-warning",
        pipelinePurchased:
          "border-transparent bg-success/10 text-success",
        pipelineAbandoned:
          "border-transparent bg-muted text-muted-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
)

export interface BadgeProps
  extends React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return (
    <div className={cn(badgeVariants({ variant }), className)} {...props} />
  )
}

export { Badge, badgeVariants }
