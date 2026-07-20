document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.card').forEach((card, index) => {
    card.style.animationDelay = `${index * 80}ms`;
    card.classList.add('animate-fade-up');
  });
});