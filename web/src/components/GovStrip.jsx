import React from 'react'

// Government-portal style utility strip + tricolour rule. Deliberately generic:
// it evokes the official design language without using any real emblem or
// claiming to be a government site (the prototype notice stays everywhere).
export default function GovStrip() {
  return (
    <>
      <div className="govstrip">
        <span>An early-warning initiative for State &amp; District Disaster
          Management Authorities</span>
        <span className="gs-r">प्रोटोटाइप · Prototype · SIH 2026 · Team Prahari</span>
      </div>
      <div className="tricolor" />
    </>
  )
}
