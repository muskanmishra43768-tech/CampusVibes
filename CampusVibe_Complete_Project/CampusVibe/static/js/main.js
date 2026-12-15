document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".flash").forEach((item) => {
    setTimeout(() => { if (item.isConnected) item.classList.add("fade-out"); }, 5000);
  });
  const dateInputs = document.querySelectorAll('input[type="date"][min]');
  dateInputs.forEach(input => input.min = new Date().toISOString().slice(0,10));
});
