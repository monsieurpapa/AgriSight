import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

// Dark is the primary experience (DESIGN.md). A saved choice from the theme
// toggle wins; otherwise default to dark.
try {
  const saved = localStorage.getItem('agrisight-theme')
  document.documentElement.classList.toggle('dark', saved !== 'light')
} catch {
  document.documentElement.classList.add('dark')
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
