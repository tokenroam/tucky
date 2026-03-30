import type { ButtonHTMLAttributes, HTMLAttributes, InputHTMLAttributes, ReactNode, TextareaHTMLAttributes } from "react";
import { Link, type LinkProps } from "react-router-dom";
import { cn } from "../lib/cn";

/**
 * 统一的表面容器。
 * 让首页、搜索、详情这些页面先有一致的“壳层感”，再按 feature 做内容差异化。
 */
export function Surface({
  className,
  children,
  ...rest
}: HTMLAttributes<HTMLElement>) {
  return (
    <section className={cn("surface", className)} {...rest}>
      {children}
    </section>
  );
}

export function SectionHeader({
  eyebrow,
  title,
  description,
  action,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="section-header">
      <div>
        {eyebrow ? <p className="eyebrow">{eyebrow}</p> : null}
        <h2 className="section-title">{title}</h2>
        {description ? <p className="section-description">{description}</p> : null}
      </div>
      {action ? <div className="section-action">{action}</div> : null}
    </div>
  );
}

export function Badge({
  tone = "neutral",
  children,
}: {
  tone?: "neutral" | "task" | "interest" | "hybrid" | "accent" | "warning";
  children: ReactNode;
}) {
  return <span className={cn("badge", `badge--${tone}`)}>{children}</span>;
}

export function Button({
  variant = "ghost",
  className,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "ghost" | "soft";
}) {
  return <button className={cn("button", `button--${variant}`, className)} {...rest} />;
}

export function LinkButton({
  variant = "ghost",
  className,
  ...rest
}: LinkProps & {
  variant?: "primary" | "ghost" | "soft";
}) {
  return <Link className={cn("button", `button--${variant}`, className)} {...rest} />;
}

export function TextInput({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn("field field--input", className)} {...rest} />;
}

export function TextArea({ className, ...rest }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={cn("field field--textarea", className)} {...rest} />;
}

export function EmptyState({
  title,
  description,
  actions,
}: {
  title: string;
  description: string;
  actions?: ReactNode;
}) {
  return (
    <div className="empty-state">
      <h3 className="empty-state__title">{title}</h3>
      <p className="empty-state__description">{description}</p>
      {actions ? <div className="empty-state__actions">{actions}</div> : null}
    </div>
  );
}

export function StatChip({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  return (
    <div className="stat-chip">
      <span className="stat-chip__label">{label}</span>
      <strong className="stat-chip__value">{value}</strong>
    </div>
  );
}
