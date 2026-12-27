import React from "react"
import { Slot } from "@radix-ui/react-slot"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "../../lib/utils"

export const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-xl font-bold transition-colors disabled:opacity-50",
  {
    variants: {
      variant: { default: "primary", outline: "outlineBtn" },
    },
    defaultVariants: {variant: "default"},
  }
)

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement>,
  VariantProps<typeof buttonVariants> {
  asChild?: boolean
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({className, variant, asChild = false, ...props}, ref) => {
    const Comp = asChild ? Slot : "button"
    return <Comp className={cn(buttonVariants({variant}), className)} ref={ref} {...props} />
  }
)
Button.displayName = "Button"
