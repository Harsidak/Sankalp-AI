import { useEffect, useRef } from 'react';

// Fades in each `.reveal` element once as it scrolls into view, staggering siblings.
export function useReveal({ threshold = 0.15, stagger = 70 } = {}) {
  const containerRef = useRef(null);

  useEffect(() => {
    const targets = containerRef.current?.querySelectorAll('.reveal') ?? [];

    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      targets.forEach((el) => el.classList.add('is-visible'));
      return undefined;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries
          .filter((entry) => entry.isIntersecting)
          .forEach(({ target }) => {
            const index = [...target.parentElement.children].indexOf(target);
            target.style.transitionDelay = `${index * stagger}ms`;
            target.classList.add('is-visible');
            observer.unobserve(target);
          });
      },
      { threshold, rootMargin: '0px 0px -8% 0px' }
    );

    targets.forEach((el) => observer.observe(el));
    return () => observer.disconnect();
  }, [threshold, stagger]);

  return containerRef;
}
