import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDate(date: string | Date): string {
  return new Date(date).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
  })
}

export function formatScore(score: number): string {
  return score.toFixed(1)
}

export function getGradeColor(grade: string): string {
  const colors: Record<string, string> = {
    "A+": "text-emerald-500",
    "A": "text-emerald-500",
    "B": "text-teal-500",
    "C": "text-amber-500",
    "D": "text-orange-500",
    "F": "text-red-500",
  }
  return colors[grade] || "text-gray-500"
}

export function getSeverityColor(severity: string): string {
  const colors: Record<string, string> = {
    CRITICAL: "bg-red-100 text-red-800 border-red-200",
    HIGH: "bg-orange-100 text-orange-800 border-orange-200",
    MEDIUM: "bg-amber-100 text-amber-800 border-amber-200",
    LOW: "bg-cyan-100 text-cyan-800 border-cyan-200",
    INFO: "bg-blue-100 text-blue-800 border-blue-200",
  }
  return colors[severity] || "bg-gray-100 text-gray-800"
}

export function getScoreColor(score: number): string {
  if (score >= 85) return "text-emerald-500"
  if (score >= 70) return "text-teal-500"
  if (score >= 50) return "text-amber-500"
  if (score >= 30) return "text-orange-500"
  return "text-red-500"
}

export function getScoreBgColor(score: number): string {
  if (score >= 85) return "bg-emerald-500"
  if (score >= 70) return "bg-teal-500"
  if (score >= 50) return "bg-amber-500"
  if (score >= 30) return "bg-orange-500"
  return "bg-red-500"
}
