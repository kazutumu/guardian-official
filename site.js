'use strict';
const players = Array.from(document.querySelectorAll('video, audio'));
document.addEventListener('play', event => {
  if (!players.includes(event.target)) return;
  for (const player of players) {
    if (player !== event.target && !player.paused) player.pause();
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

