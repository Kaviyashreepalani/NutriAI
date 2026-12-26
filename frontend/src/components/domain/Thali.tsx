import React from 'react';

/** Evenly scattered, repeatable positions inside a circle (golden-angle spiral). */
const scatter = (n: number, r: number) => Array.from({ length: n }, (_, i) => {
  const d = r * Math.sqrt((i + 0.5) / n);
  const a = i * 2.39996;
  return { x: +(d * Math.cos(a)).toFixed(1), y: +(d * Math.sin(a)).toFixed(1), turn: Math.round((a * 180) / Math.PI) % 360 };
});

const Bowl: React.FC<{ angle: number; fill: string; children: React.ReactNode }> = ({ angle, fill, children }) => {
  const a = (angle * Math.PI) / 180;
  return (
    <g transform={`translate(${(240 + 143 * Math.cos(a)).toFixed(1)} ${(240 + 143 * Math.sin(a)).toFixed(1)})`}>
      <circle r="63" cy="5" fill="#0A2927" opacity=".16" />
      <circle r="62" fill="#C3CDD0" />
      <circle r="58" fill="#EDF1F2" />
      <circle r="51" fill={fill} />
      {children}
    </g>
  );
};

const Laddoo: React.FC<{ x: number; y: number }> = ({ x, y }) => (
  <g transform={`translate(${x} ${y})`}>
    <circle r="35" cy="4" fill="#0A2927" opacity=".18" />
    <circle r="34" fill="#A8692C" />
    <circle r="29" cx="-3" cy="-4" fill="#BC7D3A" />
    {scatter(17, 27).map((p, i) => <ellipse key={i} cx={p.x} cy={p.y} rx="3" ry="1.8" transform={`rotate(${p.turn} ${p.x} ${p.y})`} fill={i % 3 ? '#F4E3BC' : '#5E3A18'} />)}
  </g>
);

/** The ingredients NutriAI works with, on a steel plate seen from above: laddoos, amla, ragi, sesame, greens and a milk shake. */
export const Thali: React.FC<{ className?: string }> = ({ className }) => (
  <svg viewBox="0 0 480 480" className={className} aria-hidden="true">
    <circle cx="240" cy="248" r="228" fill="#041614" opacity=".35" />
    <circle cx="240" cy="240" r="228" fill="#B4BFC3" />
    <circle cx="240" cy="240" r="221" fill="#E6EBEC" />
    <circle cx="240" cy="240" r="207" fill="#D3DADC" />
    <circle cx="240" cy="240" r="203" fill="#DFE5E7" />
    <Bowl angle={-90} fill="#DDE8C4">
      {[[-20, -14], [17, -20], [-3, 17], [30, 13], [-32, 18]].map(([x, y]) => (
        <g key={`${x}${y}`} transform={`translate(${x} ${y})`}>
          <circle r="17" fill="#7FA62F" /><circle r="14" cx="-2" cy="-2" fill="#9CC044" />
          <path d="M0-15V15M-13-7.5 13 7.5M-13 7.5 13-7.5" stroke="#7FA62F" strokeWidth="1.6" /><circle r="2.5" fill="#4A7314" />
        </g>
      ))}
    </Bowl>
    <Bowl angle={-18} fill="#8A4B32">
      <circle r="38" fill="#9A5A3E" /><circle r="23" cx="-3" cy="-3" fill="#AB6A4B" />
      {scatter(46, 47).map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="1.5" fill={i % 2 ? '#6B3522' : '#C78B69'} />)}
    </Bowl>
    <Bowl angle={54} fill="#D9B981">
      {scatter(64, 46).map((p, i) => <ellipse key={i} cx={p.x} cy={p.y} rx="5" ry="2.7" transform={`rotate(${p.turn} ${p.x} ${p.y})`} fill={i % 6 === 0 ? '#4B3A2C' : '#FBF0D6'} />)}
    </Bowl>
    <Bowl angle={126} fill="#F0DCC0">
      <path d="M-34 4C-28-26 20-32 31-4 38 20-4 34-16 14-24-2 2-14 10 0" fill="none" stroke="#CFA777" strokeWidth="6" strokeLinecap="round" />
      {scatter(9, 38).map((p, i) => <circle key={i} cx={p.x} cy={p.y} r="2" fill="#9A5A3E" />)}
    </Bowl>
    <Bowl angle={198} fill="#2E5E33">
      {scatter(20, 41).map((p, i) => (
        <g key={i} transform={`translate(${p.x} ${p.y}) rotate(${p.turn})`}>
          <path d="M-12 0C-6-9 7-9 13 0 7 9-6 9-12 0Z" fill={['#3F7D3F', '#5B9A4C', '#4B8A45'][i % 3]} /><path d="M-10 0H11" stroke="#BBD9A0" strokeWidth=".9" />
        </g>
      ))}
    </Bowl>
    <Laddoo x={222} y={258} /><Laddoo x={264} y={254} /><Laddoo x={242} y={222} />
  </svg>
);
