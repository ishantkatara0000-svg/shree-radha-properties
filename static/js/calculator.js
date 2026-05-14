document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-emi-calculator]").forEach((form) => {
    const output = form.querySelector(".emi-result");
    const calculate = () => {
      const amount = Number(form.amount?.value || 0);
      const annualRate = Number(form.rate?.value || 0);
      const years = Number(form.years?.value || 0);
      const monthlyRate = annualRate / 12 / 100;
      const months = years * 12;
      if (!amount || !months || !monthlyRate) return "Monthly EMI: ₹ 0";
      const emi = (amount * monthlyRate * Math.pow(1 + monthlyRate, months)) / (Math.pow(1 + monthlyRate, months) - 1);
      return `Monthly EMI: ₹ ${Math.round(emi).toLocaleString("en-IN")}`;
    };

    form.addEventListener("submit", (event) => {
      event.preventDefault();
      if (output) output.textContent = calculate();
    });

    if (output) output.textContent = calculate();
  });
});
