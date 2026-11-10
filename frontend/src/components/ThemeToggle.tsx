import React from 'react';
import { useTheme } from '../hooks/useTheme';

export const ThemeToggle: React.FC = () => {
  const { theme, setTheme } = useTheme();

  const toggle = () => {
    if (theme === 'system') setTheme('dark');
    else if (theme === 'dark') setTheme('light');
    else setTheme('system');
  };

  const getIcon = () => {
    if (theme === 'dark') return '🌙';
    if (theme === 'light') return '☀️';
    return '💻';
  };

  return (
    <button
      type="button"
      className="btn-icon"
      onClick={toggle}
      title={`Current theme: ${theme}. Click to switch.`}
      aria-label={`Toggle theme (currently ${theme})`}
    >
      <span aria-hidden="true">{getIcon()}</span>
    </button>
  );
};

