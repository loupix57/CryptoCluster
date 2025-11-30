'use client'

import { Dashboard } from '@/components/Dashboard'

/**
 * Page d'accueil - Dashboard modulaire
 * 
 * Permet de combiner plusieurs composants sur une page fullscreen
 * avec système de grille, drag & drop, et snap-to-grid
 */
export default function Home() {
  return <Dashboard fullScreen={true} />
}
