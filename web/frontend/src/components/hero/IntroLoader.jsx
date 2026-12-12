import { useEffect, useRef, useState } from 'react';
import AuraOrb from './AuraOrb';

const PARTICLE_COUNT = 18;
const BUILD_MS = 2000;
const TRAVEL_MS = 700;

// Fixed positions derived from the index, so the intro looks the same on every load.
const PARTICLES = Array.from({ length: PARTICLE_COUNT }, (_, i) => {
  const angle = (i / PARTICLE_COUNT) * Math.PI * 2;
  const radius = 240 + ((i * 53) % 180);
  return {
    x: Math.round(Math.cos(angle) * radius),
    y: Math.round(Math.sin(angle) * radius),
    size: 2 + (i % 3),
    delay: (i % 9) * 0.1,
    duration: 0.95 + (i % 2) * 0.1,
  };
});

export default function IntroLoader({ onDone }) {
  const [closing, setClosing] = useState(false);
  const travelRef = useRef(null);

  useEffect(() => {
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, []);

  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      onDone();
      return undefined;
    }

    const travelTimer = setTimeout(() => {
      const orbEl = travelRef.current;
      const heroSlot = document.querySelector('.orb-anchor');

      if (orbEl && heroSlot) {
        const from = orbEl.getBoundingClientRect();
        const to = heroSlot.getBoundingClientRect();
        const scale = to.width / from.width;
        const dx = to.left + to.width / 2 - (from.left + from.width / 2);
        const dy = to.top + to.height / 2 - (from.top + from.height / 2);
        orbEl.style.setProperty('--travel-x', `${dx}px`);
        orbEl.style.setProperty('--travel-y', `${dy}px`);
        orbEl.style.setProperty('--travel-scale', scale);
      }

      setClosing(true);
    }, BUILD_MS);

    const doneTimer = setTimeout(onDone, BUILD_MS + TRAVEL_MS);

    return () => {
      clearTimeout(travelTimer);
      clearTimeout(doneTimer);
    };
  }, [onDone]);

  return (
    <div className="intro-loader" aria-hidden="true">
      <div className={`intro-backdrop${closing ? ' is-fading' : ''}`} />

      <div className={`intro-decor${closing ? ' is-fading' : ''}`}>
        <svg className="intro-ring" viewBox="0 0 220 220">
          <circle cx="110" cy="110" r="100" />
        </svg>

        <div className="intro-flash" />

        <div className="intro-particles">
          {PARTICLES.map((p, i) => (
            <span
              key={i}
              className="intro-particle"
              style={{
                '--px': `${p.x}px`,
                '--py': `${p.y}px`,
                width: `${p.size}px`,
                height: `${p.size}px`,
                marginTop: `${-p.size / 2}px`,
                marginLeft: `${-p.size / 2}px`,
                animationDelay: `${p.delay}s`,
                animationDuration: `${p.duration}s`,
              }}
            />
          ))}
        </div>
      </div>

      <div className={`intro-orb-travel${closing ? ' is-traveling' : ''}`} ref={travelRef}>
        <div className="intro-orb-wrap">
          <AuraOrb className="intro-orb" />
        </div>
      </div>
    </div>
  );
}
