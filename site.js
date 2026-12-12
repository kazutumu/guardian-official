'use strict';
const movies = Array.from(document.querySelectorAll('video'));
document.addEventListener('play', event => {
  if (!movies.includes(event.target)) return;
  for (const movie of movies) {
    if (movie !== event.target && !movie.paused) movie.pause();
  }
}, true);
const switcher = document.querySelector('[data-language]');
if (switcher) {
  const target = switcher.getAttribute('href');
  const setTarget = () => {
    const hash = window.location.hash;
    switcher.setAttribute('href', target + (/^#[a-z][a-z0-9-]*$/.test(hash) && document.getElementById(hash.slice(1)) ? hash : ''));
  };
  setTarget();
  addEventListener('hashchange', setTarget);
}

