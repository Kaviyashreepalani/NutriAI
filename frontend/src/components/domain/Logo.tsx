import React from 'react';
import { Link } from 'react-router-dom';

export const Logo: React.FC<{ to?: string; light?: boolean }> = ({ to = '/', light }) => (
  <Link to={to} className="flex items-center gap-2.5" aria-label="NutriAI home">
    <img src="/logo.svg" alt="" className="h-8 w-8" />
    <span className={`font-display text-lg font-bold tracking-tight ${light ? 'text-white' : 'text-ink'}`}>NutriAI</span>
  </Link>
);
