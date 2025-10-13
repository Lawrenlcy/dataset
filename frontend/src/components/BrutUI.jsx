import React from 'react';

export const TOKENS = {
  radius: 'rounded-[2px]',
  borderThin: 'border-2 border-black',
  borderThick: 'border-[3px] border-black',
  focus: 'focus:outline-none focus:ring-0 focus-visible:border-4 focus-visible:border-black',
  shadowSm: 'shadow-[3px_3px_0_0_#000]',
  shadowMd: 'shadow-[6px_6px_0_0_#000]',
  shadowLg: 'shadow-[10px_10px_0_0_#000]',
  accentYellow: '#FFE066',
  accentCyan: '#67E8F9',
  accentGreen: '#86EFAC',
  danger: '#F87171',
};

export const BrutButton = ({ children, variant = 'primary', onClick, className = '', disabled = false }) => {
  const baseClass = `px-6 py-3 font-black uppercase text-sm ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.focus} transition-all`;
  
  const variants = {
    primary: `bg-black text-white hover:shadow-[6px_6px_0_0_#000] active:shadow-[2px_2px_0_0_#000] active:translate-x-1 active:translate-y-1`,
    secondary: `bg-white text-black hover:shadow-[6px_6px_0_0_#000] active:shadow-[2px_2px_0_0_#000] active:translate-x-1 active:translate-y-1`,
    danger: `bg-red-400 text-black hover:shadow-[6px_6px_0_0_#000] active:shadow-[2px_2px_0_0_#000] active:translate-x-1 active:translate-y-1`,
    success: `bg-green-300 text-black hover:shadow-[6px_6px_0_0_#000] active:shadow-[2px_2px_0_0_#000] active:translate-x-1 active:translate-y-1`,
  };

  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`${baseClass} ${variants[variant]} ${TOKENS.shadowSm} ${className} ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
    >
      {children}
    </button>
  );
};

export const BrutTag = ({ children, color = 'yellow' }) => {
  const colors = {
    yellow: 'bg-yellow-200',
    cyan: 'bg-cyan-200',
    red: 'bg-red-300',
    green: 'bg-green-200',
  };

  return (
    <span className={`inline-block px-3 py-1 ${colors[color]} ${TOKENS.borderThin} ${TOKENS.radius} font-bold text-xs uppercase`}>
      {children}
    </span>
  );
};

export const KpiCard = ({ icon: Icon, label, value, trend, color = '#FFE066' }) => {
  return (
    <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowMd} p-6 hover:shadow-[10px_10px_0_0_#000] transition-all`}>
      <div className="flex items-start justify-between mb-4">
        <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius}`} style={{ backgroundColor: color }}>
          <Icon size={24} className="text-black" />
        </div>
        {trend && (
          <div className="flex items-center gap-1 font-mono text-sm">
            <span className="font-bold">{trend}</span>
          </div>
        )}
      </div>
      <div className="font-black text-4xl mb-2 font-mono">{value}</div>
      <div className="text-sm uppercase font-bold tracking-wide">{label}</div>
    </div>
  );
};

export const Panel = ({ title, children, actions, headerColor = TOKENS.accentYellow }) => {
  return (
    <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowMd}`}>
      <div className={`flex items-center justify-between px-6 py-4 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0`} style={{ backgroundColor: headerColor }}>
        <h2 className="font-black text-xl uppercase">{title}</h2>
        {actions && <div className="flex gap-2">{actions}</div>}
      </div>
      <div className="p-6">{children}</div>
    </div>
  );
};

export const BrutInput = ({ label, value, onChange, onFocus, type = 'text', placeholder = '' }) => {
  return (
    <div className="mb-4">
      {label && <label className="block font-bold text-sm uppercase mb-2">{label}</label>}
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onFocus={onFocus}
        placeholder={placeholder}
        className={`w-full px-4 py-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.focus} font-mono`}
      />
    </div>
  );
};

export const BrutCard = ({ children, className = '' }) => {
  return (
    <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowMd} p-6 hover:shadow-[8px_8px_0_0_#000] transition-all ${className}`}>
      {children}
    </div>
  );
};
