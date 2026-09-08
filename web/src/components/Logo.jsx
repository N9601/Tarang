import React from 'react'

// Tarang's own emblem: a wave cresting over a mountain ridge inside a shield.
// Deliberately NOT any real government emblem - this is the product's identity.
export default function Logo({ size = 34 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-label="Tarang" role="img">
      <defs>
        <linearGradient id="tg" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#4a90d9" />
          <stop offset="1" stopColor="#1f4e86" />
        </linearGradient>
      </defs>
      <path d="M24 2 L44 9 V24 C44 36 35 44 24 46 C13 44 4 36 4 24 V9 Z"
        fill="url(#tg)" stroke="#7fb0e6" strokeWidth="1.2" />
      <path d="M9 30 L19 20 L27 27 L39 15" fill="none" stroke="#fff"
        strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" opacity="0.95" />
      <path d="M9 37 C15 33 19 33 24 36 C29 39 33 39 39 35" fill="none"
        stroke="#bfe0ff" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  )
}
