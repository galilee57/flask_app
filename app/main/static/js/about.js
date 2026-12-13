(() => {
  const component = document.querySelector("[data-about-skills]");
  if (!component) return;

  const skills = JSON.parse(component.dataset.aboutSkills);
  if (skills.length < 2) return;

  const typed = component.querySelector("[data-about-typed]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let timer;

  function restart() {
    window.clearTimeout(timer);
    typed.textContent = skills[0];
    if (reducedMotion.matches || document.hidden) return;

    let index = 0;
    let deleting = !component.hasAttribute("data-start-empty");
    let length = deleting ? skills[0].length : 0;
    typed.textContent = skills[0].slice(0, length);

    function step() {
      const phrase = skills[index];
      length += deleting ? -1 : 1;
      typed.textContent = phrase.slice(0, length);

      if (deleting && length === 0) {
        index = (index + 1) % skills.length;
        deleting = false;
        timer = window.setTimeout(step, 160);
      } else if (!deleting && length === phrase.length) {
        deleting = true;
        timer = window.setTimeout(step, 1500);
      } else {
        timer = window.setTimeout(step, deleting ? 24 : 47);
      }
    }

    timer = window.setTimeout(step, deleting ? 1500 : 160);
  }

  reducedMotion.addEventListener("change", restart);
  document.addEventListener("visibilitychange", restart);
  restart();
})();
