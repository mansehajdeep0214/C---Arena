import React from 'react'

export default function Logo({ size = 34, showText = true }) {
  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <svg
        width={size}
        height={size}
        viewBox="0 0 40 40"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        className="shrink-0 drop-shadow-[0_0_10px_rgba(225,29,72,0.45)]"
      >
        <defs>
          <linearGradient id="carena-crimson" x1="4" y1="4" x2="36" y2="36" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#f43f5e" />
            <stop offset="55%" stopColor="#e11d48" />
            <stop offset="100%" stopColor="#881337" />
          </linearGradient>
        </defs>
        <path
          d="M20 2.5L35.5 11.2V28.8L20 37.5L4.5 28.8V11.2L20 2.5Z"
          fill="#111116"
          stroke="url(#carena-crimson)"
          strokeWidth="2.2"
        />
        <path
          d="M26.5 14.2C24.8 12.6 22.6 11.8 20.1 11.8C15.1 11.8 11.5 15.3 11.5 20C11.5 24.7 15.1 28.2 20.1 28.2C22.7 28.2 24.9 27.3 26.6 25.6"
          stroke="#f43f5e"
          strokeWidth="3.2"
          strokeLinecap="round"
        />
        <circle cx="27.5" cy="20" r="2.1" fill="#e11d48" />
      </svg>
      {showText && (
        <div className="flex flex-col leading-none">
          <span className="text-lg font-extrabold tracking-tight text-white">
            C-<span className="text-rose-500">Arena</span>
          </span>
          <span className="text-[10px] font-medium uppercase tracking-[0.2em] text-zinc-500">
            Judge &amp; Practice
          </span>
        </div>
      )}
    </div>
  )
}
