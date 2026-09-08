import React from 'react'

// Minimal 2D mark: a flat rounded tile with a single clean wave (tarang = wave).
// No gradients, no shield - one accent colour, reads at any size.
export default function Logo({ size = 32 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" role="img" aria-label="Tarang">
      <rect x="1" y="1" width="30" height="30" rx="8" fill="#4a90d9" />
      <path d="M5 20 C9 20 9 13 13 13 C17 13 17 20 21 20 C24 20 24 15.5 27 15.5"
            fill="none" stroke="#fff" strokeWidth="2.4"
            strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="16" cy="9" r="1.7" fill="#fff" />
    </svg>
  )
}
